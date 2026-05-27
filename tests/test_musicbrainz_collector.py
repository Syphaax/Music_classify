from music_classify.models import Song
from music_classify.musicbrainz import MusicBrainzMetadataCollector


class FakeMusicBrainzClient:
    def __init__(self):
        self.calls = []

    def search_recording(self, song):
        self.calls.append(song)
        return {
            "recordings": [
                {
                    "title": "Night Walk",
                    "score": "100",
                    "tags": [
                        {"name": "jazz-hop", "count": 4},
                        {"name": "downtempo", "count": 2},
                    ],
                    "artist-credit": [{"artist": {"name": "Blue Notes"}}],
                    "releases": [{"title": "Late City"}],
                }
            ]
        }


def test_musicbrainz_collector_maps_recording_tags_to_source_tags():
    song = Song(netease_id=1001, title="Night Walk", artists=("Blue Notes",), album="Late City")
    collector = MusicBrainzMetadataCollector(FakeMusicBrainzClient())

    tags = collector.get_tags(song)

    assert [(tag.source, tag.scope, tag.tag, tag.weight) for tag in tags] == [
        ("musicbrainz", "track", "jazz-hop", 1.0),
        ("musicbrainz", "track", "downtempo", 0.5),
    ]
