import json
import sqlite3
from pathlib import Path

from music_classify.models import Song


class StateStore:
    def __init__(self, database_path: Path):
        self.database_path = database_path

    def initialize(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS songs (
                    netease_id INTEGER PRIMARY KEY,
                    title TEXT NOT NULL,
                    artists_json TEXT NOT NULL,
                    album TEXT NOT NULL,
                    first_seen_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    last_seen_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    status TEXT NOT NULL DEFAULT 'new'
                );

                CREATE TABLE IF NOT EXISTS playlist_sync (
                    netease_id INTEGER NOT NULL,
                    genre TEXT NOT NULL,
                    playlist_id TEXT NOT NULL,
                    synced_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (netease_id, genre, playlist_id),
                    FOREIGN KEY (netease_id) REFERENCES songs(netease_id)
                );
                """
            )

    def insert_new_liked_songs(self, songs: list[Song]) -> list[Song]:
        inserted: list[Song] = []
        with self._connect() as connection:
            for song in songs:
                cursor = connection.execute(
                    """
                    INSERT OR IGNORE INTO songs (netease_id, title, artists_json, album)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        song.netease_id,
                        song.title,
                        json.dumps(song.artists, ensure_ascii=False),
                        song.album,
                    ),
                )
                connection.execute(
                    "UPDATE songs SET last_seen_at = CURRENT_TIMESTAMP WHERE netease_id = ?",
                    (song.netease_id,),
                )
                if cursor.rowcount == 1:
                    inserted.append(song)
        return inserted

    def mark_playlist_synced(self, netease_id: int, genre: str, playlist_id: str) -> bool:
        with self._connect() as connection:
            cursor = connection.execute(
                """
                INSERT OR IGNORE INTO playlist_sync (netease_id, genre, playlist_id)
                VALUES (?, ?, ?)
                """,
                (netease_id, genre, playlist_id),
            )
        return cursor.rowcount == 1

    def _connect(self) -> sqlite3.Connection:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        return sqlite3.connect(self.database_path)
