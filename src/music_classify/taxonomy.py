from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class Genre:
    name: str
    playlist_name: str
    family: str
    aliases: tuple[str, ...]
    negative_tags: tuple[str, ...]
    auto_sync_threshold: float | None


@dataclass(frozen=True)
class Taxonomy:
    genres: tuple[Genre, ...]

    def lookup_alias(self, tag: str) -> list[Genre]:
        normalized = normalize_tag(tag)
        return [
            genre
            for genre in self.genres
            if normalized == normalize_tag(genre.name)
            or normalized in {normalize_tag(alias) for alias in genre.aliases}
        ]


def load_taxonomy(path: Path) -> Taxonomy:
    with path.open("r", encoding="utf-8") as handle:
        loaded = yaml.safe_load(handle)
    if not isinstance(loaded, dict) or not isinstance(loaded.get("genres"), list):
        raise ValueError(f"Taxonomy file must contain a genres list: {path}")

    genres = tuple(_parse_genre(item) for item in loaded["genres"])
    return Taxonomy(genres=genres)


def normalize_tag(value: str) -> str:
    return value.strip().lower().replace("_", " ").replace("-", " ")


def _parse_genre(item: dict[str, Any]) -> Genre:
    return Genre(
        name=str(item["name"]),
        playlist_name=str(item["playlist_name"]),
        family=str(item["family"]),
        aliases=tuple(str(alias) for alias in item.get("aliases", [])),
        negative_tags=tuple(str(tag) for tag in item.get("negative_tags", [])),
        auto_sync_threshold=(
            float(item["auto_sync_threshold"])
            if item.get("auto_sync_threshold") is not None
            else None
        ),
    )
