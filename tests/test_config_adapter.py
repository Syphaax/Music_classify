from pathlib import Path

from music_classify.config import load_config


def test_fixture_adapter_config_defaults():
    config = load_config(Path("config.example.yml"))

    assert config.adapter_mode == "fixture"
    assert config.netease_base_url == "http://127.0.0.1:3000"
    assert config.netease_request_timeout_seconds == 10.0


def test_netease_http_adapter_config(tmp_path: Path):
    config_path = tmp_path / "config.yml"
    config_path.write_text(
        "\n".join(
            [
                "database_path: music_classify.db",
                "taxonomy_path: genres.yml",
                'genre_playlist_prefix: "Genre - "',
                "dry_run: true",
                "adapter:",
                "  mode: netease_http",
                "  netease_http:",
                "    base_url: http://127.0.0.1:4000",
                "    request_timeout_seconds: 2.5",
                "thresholds:",
                "  auto_sync: 0.72",
                "  review: 0.45",
                "fixtures:",
                "  liked_songs: fixtures/liked_songs.json",
                "  metadata_cache: fixtures/metadata_cache.json",
            ]
        ),
        encoding="utf-8",
    )

    config = load_config(config_path)

    assert config.adapter_mode == "netease_http"
    assert config.netease_base_url == "http://127.0.0.1:4000"
    assert config.netease_request_timeout_seconds == 2.5
