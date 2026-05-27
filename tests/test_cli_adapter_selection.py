from pathlib import Path

from music_classify.adapters.fixture import FixtureNeteaseAdapter
from music_classify.adapters.netease_http import HttpNeteaseAdapter
from music_classify.cli import build_adapter
from music_classify.config import AppConfig


def _config(mode: str) -> AppConfig:
    return AppConfig(
        database_path=Path("music_classify.db"),
        taxonomy_path=Path("genres.yml"),
        liked_fixture_path=Path("fixtures/liked_songs.json"),
        metadata_cache_path=Path("fixtures/metadata_cache.json"),
        genre_playlist_prefix="Genre - ",
        auto_sync_threshold=0.72,
        review_threshold=0.45,
        dry_run=True,
        adapter_mode=mode,
        netease_base_url="http://127.0.0.1:3000",
        netease_request_timeout_seconds=10.0,
        metadata_provider="cache",
        musicbrainz_base_url="https://musicbrainz.org/ws/2",
        musicbrainz_user_agent="MusicClassify/0.1.0",
    )


def test_build_adapter_returns_fixture_adapter():
    assert isinstance(build_adapter(_config("fixture")), FixtureNeteaseAdapter)


def test_build_adapter_returns_netease_http_adapter():
    assert isinstance(build_adapter(_config("netease_http")), HttpNeteaseAdapter)


def test_build_adapter_rejects_unknown_mode():
    try:
        build_adapter(_config("unknown"))
    except ValueError as error:
        assert "Unsupported adapter mode" in str(error)
    else:
        raise AssertionError("Expected ValueError")
