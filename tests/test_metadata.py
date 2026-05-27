from pathlib import Path

from music_classify.adapters.fixture import FixtureNeteaseAdapter
from music_classify.metadata import MetadataCache


def test_fixture_adapter_reads_liked_songs():
    adapter = FixtureNeteaseAdapter(Path("fixtures/liked_songs.json"))

    songs = adapter.fetch_liked_songs()

    assert [song.netease_id for song in songs] == [1001, 1002, 1003]


def test_metadata_cache_returns_source_tags():
    cache = MetadataCache(Path("fixtures/metadata_cache.json"))

    tags = cache.get_tags(1001)

    assert [tag.tag for tag in tags] == ["jazz-hop", "downtempo", "instrumental hip-hop"]
