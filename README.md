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
