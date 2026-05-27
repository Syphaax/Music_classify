import json
from typing import Any, Protocol

from music_classify.models import Song


class JsonClient(Protocol):
    def get_json(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        pass


class HttpNeteaseAdapter:
    def __init__(self, client: JsonClient):
        self.client = client

    def fetch_liked_songs(self) -> list[Song]:
        user_id = self._current_user_id()
        liked_ids = self._liked_ids(user_id)
        if not liked_ids:
            return []
        details = self.client.get_json("/song/detail", {"ids": _netease_ids_param(liked_ids)})
        return [_parse_song(item) for item in details.get("songs", [])]

    def _current_user_id(self) -> int:
        payload = self.client.get_json("/user/account")
        profile = payload.get("profile")
        if not isinstance(profile, dict) or profile.get("userId") is None:
            raise ValueError("NetEase API did not return a logged-in user profile")
        return int(profile["userId"])

    def _liked_ids(self, user_id: int) -> list[int]:
        payload = self.client.get_json("/likelist", {"uid": user_id})
        ids = payload.get("ids", [])
        if not isinstance(ids, list):
            raise ValueError("NetEase likelist response did not contain an ids list")
        return [int(item) for item in ids]


def _netease_ids_param(ids: list[int]) -> str:
    return json.dumps(ids, separators=(",", ":"))


def _parse_song(item: dict[str, Any]) -> Song:
    artists = item.get("ar", [])
    album = item.get("al", {})
    return Song(
        netease_id=int(item["id"]),
        title=str(item["name"]),
        artists=tuple(str(artist["name"]) for artist in artists),
        album=str(album.get("name", "")),
    )
