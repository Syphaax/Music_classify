import json
from pathlib import Path
from typing import Any

from music_classify.models import SourceTag


class MetadataCache:
    def __init__(self, cache_path: Path):
        self.cache_path = cache_path
        self._data = self._load()

    def get_tags(self, netease_id: int) -> list[SourceTag]:
        entries = self._data.get(str(netease_id), [])
        return [_parse_tag(entry) for entry in entries]

    def _load(self) -> dict[str, list[dict[str, Any]]]:
        with self.cache_path.open("r", encoding="utf-8") as handle:
            loaded = json.load(handle)
        if not isinstance(loaded, dict):
            raise ValueError("Metadata cache must contain an object keyed by NetEase ID")
        return loaded


def _parse_tag(entry: dict[str, Any]) -> SourceTag:
    return SourceTag(
        source=str(entry["source"]),
        scope=str(entry["scope"]),
        tag=str(entry["tag"]),
        weight=float(entry["weight"]),
    )
