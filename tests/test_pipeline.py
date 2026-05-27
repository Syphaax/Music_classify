from pathlib import Path

from music_classify.adapters.fixture import FixtureNeteaseAdapter
from music_classify.classifier import GenreClassifier
from music_classify.metadata import MetadataCache
from music_classify.pipeline import DryRunPipeline
from music_classify.state import StateStore
from music_classify.taxonomy import load_taxonomy


def test_pipeline_only_processes_new_songs(tmp_path: Path):
    taxonomy = load_taxonomy(Path("genres.yml"))
    pipeline = DryRunPipeline(
        adapter=FixtureNeteaseAdapter(Path("fixtures/liked_songs.json")),
        store=StateStore(tmp_path / "state.db"),
        metadata=MetadataCache(Path("fixtures/metadata_cache.json")),
        classifier=GenreClassifier(taxonomy, auto_sync_threshold=0.72, review_threshold=0.45),
    )

    first = pipeline.run()
    second = pipeline.run()

    assert first.new_song_count == 3
    assert second.new_song_count == 0
    assert [item.song.netease_id for item in first.auto_sync_items] == [1001, 1001, 1002]
    assert [item.song.netease_id for item in first.review_items] == [1003]
