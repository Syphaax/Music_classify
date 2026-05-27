from pathlib import Path

from music_classify.config import load_config


def test_metadata_config_defaults_to_cache():
    config = load_config(Path("config.example.yml"))

    assert config.metadata_provider == "cache"
    assert config.musicbrainz_base_url == "https://musicbrainz.org/ws/2"
    assert config.musicbrainz_user_agent == "MusicClassify/0.1.0"


def test_metadata_config_accepts_musicbrainz(tmp_path: Path):
    config_path = tmp_path / "config.yml"
    config_path.write_text(
        "\n".join(
            [
                "database_path: music_classify.db",
                "taxonomy_path: genres.yml",
                'genre_playlist_prefix: "Genre - "',
                "dry_run: true",
                "adapter:",
                "  mode: fixture",
                "thresholds:",
                "  auto_sync: 0.72",
                "  review: 0.45",
                "fixtures:",
                "  liked_songs: fixtures/liked_songs.json",
                "  metadata_cache: fixtures/metadata_cache.json",
                "metadata:",
                "  provider: musicbrainz",
                "  musicbrainz:",
                "    base_url: http://127.0.0.1:4000/ws/2",
                "    user_agent: TestAgent/1.0",
            ]
        ),
        encoding="utf-8",
    )

    config = load_config(config_path)

    assert config.metadata_provider == "musicbrainz"
    assert config.musicbrainz_base_url == "http://127.0.0.1:4000/ws/2"
    assert config.musicbrainz_user_agent == "TestAgent/1.0"
