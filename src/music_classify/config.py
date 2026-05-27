from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class AppConfig:
    database_path: Path
    taxonomy_path: Path
    liked_fixture_path: Path
    metadata_cache_path: Path
    genre_playlist_prefix: str
    auto_sync_threshold: float
    review_threshold: float
    dry_run: bool
    adapter_mode: str
    netease_base_url: str
    netease_request_timeout_seconds: float
    metadata_provider: str
    musicbrainz_base_url: str
    musicbrainz_user_agent: str


def load_config(path: Path) -> AppConfig:
    data = _load_yaml(path)
    thresholds = data["thresholds"]
    fixtures = data["fixtures"]
    adapter = data.get("adapter", {})
    netease_http = adapter.get("netease_http", {})
    metadata = data.get("metadata", {})
    musicbrainz = metadata.get("musicbrainz", {})
    return AppConfig(
        database_path=Path(data["database_path"]),
        taxonomy_path=Path(data["taxonomy_path"]),
        liked_fixture_path=Path(fixtures["liked_songs"]),
        metadata_cache_path=Path(fixtures["metadata_cache"]),
        genre_playlist_prefix=str(data["genre_playlist_prefix"]),
        auto_sync_threshold=float(thresholds["auto_sync"]),
        review_threshold=float(thresholds["review"]),
        dry_run=bool(data["dry_run"]),
        adapter_mode=str(adapter.get("mode", "fixture")),
        netease_base_url=str(netease_http.get("base_url", "http://127.0.0.1:3000")),
        netease_request_timeout_seconds=float(
            netease_http.get("request_timeout_seconds", 10.0)
        ),
        metadata_provider=str(metadata.get("provider", "cache")),
        musicbrainz_base_url=str(
            musicbrainz.get("base_url", "https://musicbrainz.org/ws/2")
        ),
        musicbrainz_user_agent=str(
            musicbrainz.get("user_agent", "MusicClassify/0.1.0")
        ),
    )


def _load_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        loaded = yaml.safe_load(handle)
    if not isinstance(loaded, dict):
        raise ValueError(f"Config file must contain a mapping: {path}")
    return loaded
