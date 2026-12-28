# Ani-Proxy

A standalone terminal anime client with built-in HTTP/SOCKS proxy support — no `ani-cli` dependency required.

## Features

- **Completely standalone:** Searches AllAnime, lists episodes, resolves streams (including `tobeparsed` AES-GCM payloads and provider URL decoding), and launches `mpv` (or `vlc`) directly.
- **Selective proxying:** Routes AllAnime API requests through a proxy while playing video streams directly.
- **Flexible proxy modes:** Use automatic proxy discovery/caching, `--proxy <url>` / `ANI_PROXY` (`http://`, `https://`, `socks5://`, `socks5h://`), or `--direct`.
- **Interactive controls:** `fzf` picker (with a built-in numbered menu fallback), sub/dub toggle, quality selection, next/prev/replay controls, and XDG watch history (`-c` / `--continue`).

## Requirements

- `python3` (with `cryptography` for encrypted `tobeparsed` responses)
- `curl`
- `mpv` (or another player via `--player`)
- `fzf` (optional; falls back to a numbered prompt)

## Installation

Install into `~/.local/bin`:

```bash
make install
```

Or install to a custom prefix (e.g. `/usr/local`):

```bash
sudo make install PREFIX=/usr/local
```

Run tests:

```bash
make test
```

## Usage

```bash
# Search interactively
ani-proxy

# Search directly, pick quality or episode
ani-proxy "one piece"
ani-proxy -q 720 -e 1 "frieren"
ani-proxy -d "cowboy bebop"

# Resume from watch history
ani-proxy -c

# Use a custom proxy or connect directly
ani-proxy --proxy socks5h://127.0.0.1:9050 "naruto"
ANI_PROXY=http://127.0.0.1:8080 ani-proxy
ani-proxy --direct "bleach"

# Cache & history controls
ani-proxy --refresh
ani-proxy --no-cache
ani-proxy --clear-cache
ani-proxy --delete-history

# Print the resolved stream URL without launching a player
ani-proxy --url -e 1 "frieren"
```
