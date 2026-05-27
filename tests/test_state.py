from pathlib import Path

from music_classify.models import Song
from music_classify.state import StateStore


def test_insert_new_songs_skips_existing(tmp_path: Path):
    store = StateStore(tmp_path / "state.db")
    store.initialize()

    songs = [
        Song(netease_id=1, title="A", artists=("Artist",), album="Album"),
        Song(netease_id=2, title="B", artists=("Artist",), album="Album"),
    ]

    first = store.insert_new_liked_songs(songs)
    second = store.insert_new_liked_songs(songs)

    assert [song.netease_id for song in first] == [1, 2]
    assert second == []


def test_record_playlist_sync_is_idempotent(tmp_path: Path):
    store = StateStore(tmp_path / "state.db")
    store.initialize()

    song = Song(netease_id=1, title="A", artists=("Artist",), album="Album")
    store.insert_new_liked_songs([song])

    assert store.mark_playlist_synced(1, "jazz hiphop", "playlist-1") is True
    assert store.mark_playlist_synced(1, "jazz hiphop", "playlist-1") is False
