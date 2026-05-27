import runpy
import sys
from pathlib import Path


def test_python_module_cli_prints_dry_run_report(
    capsys,
    monkeypatch,
    tmp_path: Path,
):
    config_path = tmp_path / "config.yml"
    config_path.write_text(
        "\n".join(
            [
                f"database_path: {tmp_path / 'state.db'}",
                f"taxonomy_path: {Path('genres.yml').resolve()}",
                'genre_playlist_prefix: "Genre - "',
                "dry_run: true",
                "thresholds:",
                "  auto_sync: 0.72",
                "  review: 0.45",
                "fixtures:",
                f"  liked_songs: {Path('fixtures/liked_songs.json').resolve()}",
                f"  metadata_cache: {Path('fixtures/metadata_cache.json').resolve()}",
            ]
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(
        sys,
        "argv",
        ["music-classify", "dry-run", "--config", str(config_path)],
    )
    monkeypatch.delitem(sys.modules, "music_classify.cli", raising=False)

    runpy.run_module("music_classify.cli", run_name="__main__")

    output = capsys.readouterr().out
    assert "Music Classify dry-run report" in output
    assert "New songs: 3" in output
