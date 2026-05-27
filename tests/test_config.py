from pathlib import Path

from music_classify.config import load_config


def test_load_config_defaults():
    config = load_config(Path("config.example.yml"))

    assert config.database_path == Path("music_classify.db")
    assert config.genre_playlist_prefix == "Genre - "
    assert config.auto_sync_threshold == 0.72
    assert config.review_threshold == 0.45
    assert config.dry_run is True
