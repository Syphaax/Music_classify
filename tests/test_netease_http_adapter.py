from music_classify.adapters.netease_http import HttpNeteaseAdapter


class FakeClient:
    def __init__(self):
        self.calls = []

    def get_json(self, path, params=None):
        self.calls.append((path, params or {}))
        if path == "/user/account":
            return {"code": 200, "profile": {"userId": 42}}
        if path == "/likelist":
            return {"code": 200, "ids": [1001, 1002]}
        if path == "/song/detail":
            return {
                "code": 200,
                "songs": [
                    {
                        "id": 1001,
                        "name": "Night Walk",
                        "ar": [{"name": "Blue Notes"}],
                        "al": {"name": "Late City"},
                    },
                    {
                        "id": 1002,
                        "name": "Afterimage",
                        "ar": [{"name": "Signal Hill"}],
                        "al": {"name": "Long Roads"},
                    },
                ],
            }
        raise AssertionError(path)


def test_fetch_liked_songs_reads_account_likelist_and_song_details():
    client = FakeClient()
    adapter = HttpNeteaseAdapter(client)

    songs = adapter.fetch_liked_songs()

    assert [song.netease_id for song in songs] == [1001, 1002]
    assert songs[0].title == "Night Walk"
    assert songs[0].artists == ("Blue Notes",)
    assert songs[0].album == "Late City"
    assert client.calls == [
        ("/user/account", {}),
        ("/likelist", {"uid": 42}),
        ("/song/detail", {"ids": "[1001,1002]"}),
    ]


def test_adapter_exposes_no_write_methods():
    adapter = HttpNeteaseAdapter(FakeClient())

    assert not hasattr(adapter, "create_playlist")
    assert not hasattr(adapter, "add_tracks_to_playlist")
