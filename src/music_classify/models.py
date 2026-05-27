from dataclasses import dataclass
from enum import StrEnum


class ClassificationStatus(StrEnum):
    NEW = "new"
    CLASSIFIED = "classified"
    REVIEW = "review"
    IGNORED = "ignored"


@dataclass(frozen=True)
class Song:
    netease_id: int
    title: str
    artists: tuple[str, ...]
    album: str


@dataclass(frozen=True)
class SourceTag:
    source: str
    scope: str
    tag: str
    weight: float


@dataclass(frozen=True)
class GenreDecision:
    genre: str
    score: float
    status: ClassificationStatus
    reasons: tuple[str, ...]
