from pathlib import Path

from music_classify.cli import build_metadata_collector
from music_classify.config import AppConfig
from music_classify.metadata import CacheMetadataCollector
from music_classify.musicbrainz import MusicBrainzMetadataCollector


def _config(provider: str) -> AppConfig:
    return AppConfig(
        database_path=Path("music_classify.db"),
        taxonomy_path=Path("genres.yml"),
        liked_fixture_path=Path("fixtures/liked_songs.json"),
        metadata_cache_path=Path("fixtures/metadata_cache.json"),
        genre_playlist_prefix="Genre - ",
        auto_sync_threshold=0.72,
        review_threshold=0.45,
        dry_run=True,
        adapter_mode="fixture",
        netease_base_url="http://127.0.0.1:3000",
        netease_request_timeout_seconds=10.0,
        metadata_provider=provider,
        musicbrainz_base_url="https://musicbrainz.org/ws/2",
        musicbrainz_user_agent="MusicClassify/0.1.0",
    )


def test_build_metadata_collector_returns_cache_collector():
    collector = build_metadata_collector(_config("cache"))

    assert isinstance(collector, CacheMetadataCollector)


def test_build_metadata_collector_returns_musicbrainz_collector():
    collector = build_metadata_collector(_config("musicbrainz"))

    assert isinstance(collector, MusicBrainzMetadataCollector)


def test_build_metadata_collector_rejects_unknown_provider():
    try:
        build_metadata_collector(_config("unknown"))
    except ValueError as error:
        assert "Unsupported metadata provider" in str(error)
    else:
        raise AssertionError("Expected ValueError")
