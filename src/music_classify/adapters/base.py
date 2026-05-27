from typing import Protocol

from music_classify.models import Song


class NeteaseAdapter(Protocol):
    def fetch_liked_songs(self) -> list[Song]:
        """Return songs from the liked playlist without modifying NetEase state."""
