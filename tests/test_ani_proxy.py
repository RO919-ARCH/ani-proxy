import base64
import hashlib
import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "ani-proxy"


def load_ani_proxy():
    loader = importlib.machinery.SourceFileLoader("ani_proxy_mod", str(SCRIPT_PATH))
    spec = importlib.util.spec_from_loader("ani_proxy_mod", loader)
    assert spec is not None
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


ani = load_ani_proxy()


def xor56_encode(text: str) -> str:
    return "--" + bytes(b ^ 0x38 for b in text.encode("utf-8")).hex()


class TestAniProxy(unittest.TestCase):
    def test_normalize_proxy_url(self):
        self.assertEqual(ani.normalize_proxy_url("127.0.0.1:8080"), "http://127.0.0.1:8080")
        self.assertEqual(ani.normalize_proxy_url("socks5h://127.0.0.1:9050"), "socks5h://127.0.0.1:9050")
        self.assertEqual(ani.normalize_proxy_url("https://proxy.example:443"), "https://proxy.example:443")

    def test_decode_provider_url(self):
        encoded = xor56_encode("/apivtwo/clock?id=abc123")
        self.assertEqual(
            ani.decode_provider_url(encoded),
            "https://allanime.day/apivtwo/clock.json?id=abc123",
        )
        direct = xor56_encode("https://cdn.example/video.m3u8")
        self.assertEqual(ani.decode_provider_url(direct), "https://cdn.example/video.m3u8")
        plain = "https://cdn.example/plain.mp4"
        self.assertEqual(ani.decode_provider_url(plain), plain)

    def test_unwrap_api_response_plain_and_tobeparsed(self):
        plain = json.dumps({"data": {"ok": True}})
        self.assertEqual(ani.unwrap_api_response(plain), {"data": {"ok": True}})

        inner = json.dumps({"data": {"episode": {"episodeString": "1"}}}).encode("utf-8")
        key = hashlib.sha256(b"simtVuagFbGR2K7P").digest()
        iv = b"0123456789ab"
        ct = AESGCM(key).encrypt(iv, inner, None)
        wrapped = json.dumps({"tobeparsed": base64.b64encode(iv + ct).decode("ascii")})
        self.assertEqual(
            ani.unwrap_api_response(wrapped),
            {"data": {"episode": {"episodeString": "1"}}},
        )

    def test_episode_sort_key(self):
        eps = ["10", "2", "1", "12.5", "12", "special"]
        self.assertEqual(sorted(eps, key=ani.episode_sort_key), ["1", "2", "10", "12", "12.5", "special"])

    def test_select_stream(self):
        streams = [
            {"url": "https://cdn/360.mp4", "resolution": "360p"},
            {"url": "https://cdn/1080.mp4", "resolution": "1080p"},
            {"url": "https://cdn/720.mp4", "resolution": "720p"},
        ]
        self.assertEqual(ani.select_stream(streams, "best")["resolution"], "1080p")
        self.assertEqual(ani.select_stream(streams, "worst")["resolution"], "360p")
        self.assertEqual(ani.select_stream(streams, "720")["resolution"], "720p")
        self.assertEqual(ani.select_stream(streams, "480")["resolution"], "360p")

    def test_allanime_client_flows(self):
        class FakeCurl:
            def graphql(self, query, variables, **kwargs):
                if "shows(" in query:
                    return {
                        "data": {
                            "shows": {
                                "edges": [
                                    {"_id": "id1", "name": "One Piece", "availableEpisodes": {"sub": 1000, "dub": 900}},
                                    {"_id": "id2", "name": "Empty Show", "availableEpisodes": {"sub": 0}},
                                ]
                            }
                        }
                    }
                if "availableEpisodesDetail" in query:
                    return {"data": {"show": {"_id": "id1", "availableEpisodesDetail": {"sub": ["2", "1", "10"]}}}}
                return {
                    "data": {
                        "episode": {
                            "episodeString": "1",
                            "sourceUrls": [
                                {"sourceName": "Default", "sourceUrl": xor56_encode("/apivtwo/clock?id=xyz")},
                                {"sourceName": "Direct", "sourceUrl": xor56_encode("https://cdn.example/ep1.m3u8")},
                            ],
                        }
                    }
                }

            def request(self, url, **kwargs):
                assert "clock.json" in url
                return json.dumps(
                    {
                        "links": [
                            {"link": "https://cdn.example/ep1_720.mp4", "resolutionStr": "720p"},
                            {"link": "https://cdn.example/ep1_1080.mp4", "resolutionStr": "1080p"},
                        ]
                    }
                )

        client = ani.AllAnimeClient(FakeCurl())
        shows = client.search("One Piece")
        self.assertEqual(shows, [{"id": "id1", "name": "One Piece", "episodes": 1000}])

        episodes = client.list_episodes("id1")
        self.assertEqual(episodes, ["1", "2", "10"])

        streams = client.get_streams("id1", "1")
        self.assertEqual(len(streams), 3)
        self.assertEqual(ani.select_stream(streams, "best")["url"], "https://cdn.example/ep1_1080.mp4")

    def test_null_episode_and_graphql_errors(self):
        class NullEpisodeCurl:
            def graphql(self, query, variables, **kwargs):
                return {"data": {"episode": None}}

        client = ani.AllAnimeClient(NullEpisodeCurl())
        self.assertEqual(client.get_streams("id1", "1180"), [])

        class ErrorCurl:
            def graphql(self, query, variables, **kwargs):
                return {"data": {"episode": None}, "errors": [{"message": "Rate limited"}]}

        err_client = ani.AllAnimeClient(ErrorCurl())
        with self.assertRaisesRegex(RuntimeError, "Rate limited"):
            err_client.get_streams("id1", "1180")

    def test_cli_flags_help_and_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = os.environ.copy()
            env["XDG_CACHE_HOME"] = f"{tmp}/cache"
            env["XDG_STATE_HOME"] = f"{tmp}/state"

            res_help = subprocess.run([str(SCRIPT_PATH), "--help"], capture_output=True, text=True, env=env, check=True)
            self.assertIn("--proxy", res_help.stdout)
            self.assertIn("--direct", res_help.stdout)

            cache_file = Path(env["XDG_CACHE_HOME"]) / "ani-proxy" / "proxy.cache"
            cache_file.parent.mkdir(parents=True)
            cache_file.write_text("http://1.2.3.4:8080\n", encoding="utf-8")
            subprocess.run([str(SCRIPT_PATH), "--clear-cache"], capture_output=True, text=True, env=env, check=True)
            self.assertFalse(cache_file.exists())

            hist_file = Path(env["XDG_STATE_HOME"]) / "ani-proxy" / "history.json"
            hist_file.parent.mkdir(parents=True)
            hist_file.write_text("[]\n", encoding="utf-8")
            subprocess.run([str(SCRIPT_PATH), "--delete-history"], capture_output=True, text=True, env=env, check=True)
            self.assertFalse(hist_file.exists())


if __name__ == "__main__":
    unittest.main()
