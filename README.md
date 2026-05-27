# Music Classify

Local incremental genre classifier for NetEase Cloud Music liked songs.

The MVP uses fixture data and dry-run reports only. It does not modify NetEase playlists.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

## Dry Run

```bash
music-classify dry-run --config config.example.yml
```

## Read From NetEase

The live adapter expects a locally running NeteaseCloudMusicApi-compatible HTTP service.

```bash
npx NeteaseCloudMusicApi
```

Keep the service running, log in through its QR flow according to that project's docs, then create a local config that switches the adapter:

```yaml
adapter:
  mode: netease_http
  netease_http:
    base_url: http://127.0.0.1:3000
    request_timeout_seconds: 10.0
```

Then run:

```bash
music-classify dry-run --config config.local.yml
```

This mode reads account, liked song IDs, and song details. It does not create playlists, add songs, delete songs, or modify the original liked playlist.
