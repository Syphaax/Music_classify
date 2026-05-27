import json
from pathlib import Path
from typing import Any

from music_classify.models import Song


class FixtureNeteaseAdapter:
    def __init__(self, fixture_path: Path):
        self.fixture_path = fixture_path

    def fetch_liked_songs(self) -> list[Song]:
        with self.fixture_path.open("r", encoding="utf-8") as handle:
            loaded = json.load(handle)
        if not isinstance(loaded, list):
            raise ValueError("Liked songs fixture must contain a list")
        return [_parse_song(item) for item in loaded]


def _parse_song(item: dict[str, Any]) -> Song:
    return Song(
        netease_id=int(item["netease_id"]),
        title=str(item["title"]),
        artists=tuple(str(artist) for artist in item["artists"]),
        album=str(item["album"]),
    )
