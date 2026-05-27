import json
from typing import Any, Protocol
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from music_classify.models import Song, SourceTag


class MusicBrainzClientProtocol(Protocol):
    def search_recording(self, song: Song) -> dict[str, Any]:
        pass


class MusicBrainzHttpClient:
    def __init__(self, base_url: str, user_agent: str, timeout_seconds: float = 10.0):
        self.base_url = base_url.rstrip("/")
        self.user_agent = user_agent
        self.timeout_seconds = timeout_seconds

    def search_recording(self, song: Song) -> dict[str, Any]:
        query = _recording_query(song)
        url = f"{self.base_url}/recording?{urlencode({'query': query, 'fmt': 'json'})}"
        request = Request(url, headers={"User-Agent": self.user_agent}, method="GET")
        with urlopen(request, timeout=self.timeout_seconds) as response:
            decoded = json.loads(response.read().decode("utf-8"))
        if not isinstance(decoded, dict):
            raise ValueError("MusicBrainz response must be a JSON object")
        return decoded


class MusicBrainzMetadataCollector:
    def __init__(self, client: MusicBrainzClientProtocol):
        self.client = client

    def get_tags(self, song: Song) -> list[SourceTag]:
        payload = self.client.search_recording(song)
        recordings = payload.get("recordings", [])
        if not recordings:
            return []
        best = recordings[0]
        tags = best.get("tags", [])
        if not isinstance(tags, list):
            return []
        max_count = max((int(tag.get("count", 1)) for tag in tags), default=1)
        return [
            SourceTag(
                source="musicbrainz",
                scope="track",
                tag=str(tag["name"]),
                weight=int(tag.get("count", 1)) / max_count,
            )
            for tag in tags
            if tag.get("name")
        ]


def _recording_query(song: Song) -> str:
    artist = song.artists[0] if song.artists else ""
    parts = [f'recording:"{song.title}"']
    if artist:
        parts.append(f'artist:"{artist}"')
    if song.album:
        parts.append(f'release:"{song.album}"')
    return " AND ".join(parts)
