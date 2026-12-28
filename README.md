# Ani-Proxy

A Bash wrapper around [`ani-cli`](https://github.com/pystardust/ani-cli) that routes AllAnime API requests through an HTTP or SOCKS proxy while leaving media streams direct.

## Features

- **Selective proxying:** Only requests to `allanime.day` are routed through the proxy; video streams go direct.
- **Custom proxy support:** Pass `--proxy <url>` or set `ANI_PROXY` (supports `http://`, `https://`, `socks5://`, `socks5h://`, or bare `host:port`).
- **XDG cache:** Caches the last working proxy in `${XDG_CACHE_HOME:-$HOME/.cache}/ani-proxy/proxy.cache`.
- **Safe cleanup:** Uses `EXIT`/`INT`/`TERM` traps so temporary wrapper directories and background probe jobs are always cleaned up.
- **Clean argument passthrough:** All unknown flags (including `-h`/`--help`) are forwarded directly to `ani-cli`.

## Requirements

- `bash`
- `curl`
- `ani-cli`
- GNU `sed`

## Installation

Install into `~/.local/bin`:

```bash
make install
```

Or install to a custom prefix (e.g. `/usr/local`):

```bash
sudo make install PREFIX=/usr/local
```

Uninstall:

```bash
make uninstall
```

## Usage

```bash
# Run ani-cli with automatic proxy discovery/caching
ani-proxy

# Forward any ani-cli arguments as usual
ani-proxy -q 1080p "one piece"

# Use a custom proxy (HTTP or SOCKS5)
ani-proxy --proxy socks5h://127.0.0.1:9050
ANI_PROXY=http://127.0.0.1:8080 ani-proxy

# Refresh or bypass the cached proxy
ani-proxy --refresh
ani-proxy --no-cache
ani-proxy --clear-cache

# Keep allowAdult:false instead of enabling adult results
ani-proxy --no-adult

# Show ani-proxy help (regular -h/--help goes to ani-cli)
ani-proxy --proxy-help
```
