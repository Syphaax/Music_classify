# Music Classifier MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a local dry-run MVP that incrementally detects newly liked NetEase songs, classifies them into editable genre categories from cached metadata, and reports planned playlist additions without modifying any NetEase playlist.

**Architecture:** The MVP uses a Python package with focused modules for configuration, taxonomy loading, SQLite state, metadata collection, genre scoring, and reporting. NetEase access is represented by a protocol and a fixture adapter first, so the core safety and incremental behavior can be tested before live login or playlist writes are added.

**Tech Stack:** Python 3.11+, SQLite, PyYAML, pytest, Ruff, standard-library `argparse`, `dataclasses`, and `sqlite3`.

---

## Scope

This plan implements the first implementation slice from the design spec:

- Initialize config, taxonomy, and SQLite state.
- Fetch liked song IDs through an adapter interface, using a fixture adapter for tests and local dry runs.
- Insert only new songs into SQLite.
- Classify new songs from cached metadata.
- Produce a dry-run report showing planned playlist additions and review items.

Live NetEase QR login, live external metadata calls, and real playlist writes are intentionally outside this MVP plan. The adapter interfaces created here make those features addable without changing the tested core pipeline.

## File Structure

- Create `pyproject.toml`: package metadata, dependencies, test and lint config.
- Create `README.md`: local setup and dry-run usage.
- Create `config.example.yml`: user-editable defaults.
- Create `genres.yml`: built-in taxonomy with at least 50 canonical genres.
- Create `fixtures/liked_songs.json`: fixture liked playlist input.
- Create `fixtures/metadata_cache.json`: fixture source tags for local classification.
- Create `src/music_classify/__init__.py`: package marker and version.
- Create `src/music_classify/models.py`: shared dataclasses and enums.
- Create `src/music_classify/config.py`: config loading and validation.
- Create `src/music_classify/taxonomy.py`: genre taxonomy loading and alias lookup.
- Create `src/music_classify/state.py`: SQLite schema and incremental state operations.
- Create `src/music_classify/adapters/base.py`: NetEase adapter protocol.
- Create `src/music_classify/adapters/fixture.py`: fixture adapter for dry-run development.
- Create `src/music_classify/metadata.py`: cached metadata collector.
- Create `src/music_classify/classifier.py`: explainable genre scoring.
- Create `src/music_classify/pipeline.py`: orchestration for one dry-run sync.
- Create `src/music_classify/report.py`: terminal report rendering.
- Create `src/music_classify/cli.py`: command-line entry point.
- Create `tests/test_config.py`: config tests.
- Create `tests/test_taxonomy.py`: taxonomy and genre count tests.
- Create `tests/test_state.py`: incremental SQLite tests.
- Create `tests/test_classifier.py`: scoring and review routing tests.
- Create `tests/test_pipeline.py`: end-to-end dry-run pipeline tests.

---

### Task 1: Project Scaffold

**Files:**
- Create: `pyproject.toml`
- Create: `README.md`
- Create: `src/music_classify/__init__.py`
- Create: `tests/test_import.py`

- [ ] **Step 1: Write the failing import test**

Create `tests/test_import.py`:

```python
def test_package_imports():
    import music_classify

    assert music_classify.__version__ == "0.1.0"
```

- [ ] **Step 2: Run the test to verify it fails**

Run:

```bash
python -m pytest tests/test_import.py -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'music_classify'`.

- [ ] **Step 3: Add package scaffold**

Create `pyproject.toml`:

```toml
[project]
name = "music-classify"
version = "0.1.0"
description = "Local incremental genre classifier for NetEase liked music."
requires-python = ">=3.11"
dependencies = [
  "PyYAML>=6.0.1",
]

[project.optional-dependencies]
dev = [
  "pytest>=8.2.0",
  "ruff>=0.5.0",
]

[project.scripts]
music-classify = "music_classify.cli:main"

[build-system]
requires = ["setuptools>=69.0"]
build-backend = "setuptools.build_meta"

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src"]

[tool.ruff]
line-length = 100
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B"]
```

Create `src/music_classify/__init__.py`:

```python
__version__ = "0.1.0"
```

Create `README.md`:

```markdown
# Music Classify

Local incremental genre classifier for NetEase Cloud Music liked songs.

The MVP uses fixture data and dry-run reports only. It does not modify NetEase playlists.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

## Dry Run

```bash
music-classify dry-run --config config.example.yml
```
```

- [ ] **Step 4: Run the test to verify it passes**

Run:

```bash
python -m pytest tests/test_import.py -v
```

Expected: PASS with `1 passed`.

- [ ] **Step 5: Run lint**

Run:

```bash
python -m ruff check .
```

Expected: PASS with `All checks passed!`.

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml README.md src/music_classify/__init__.py tests/test_import.py
git commit -m "chore: scaffold python project"
```

---

### Task 2: Config And Genre Taxonomy

**Files:**
- Create: `config.example.yml`
- Create: `genres.yml`
- Create: `src/music_classify/config.py`
- Create: `src/music_classify/taxonomy.py`
- Create: `tests/test_config.py`
- Create: `tests/test_taxonomy.py`

- [ ] **Step 1: Write failing config tests**

Create `tests/test_config.py`:

```python
from pathlib import Path

from music_classify.config import load_config


def test_load_config_defaults():
    config = load_config(Path("config.example.yml"))

    assert config.database_path == Path("music_classify.db")
    assert config.genre_playlist_prefix == "Genre - "
    assert config.auto_sync_threshold == 0.72
    assert config.review_threshold == 0.45
    assert config.dry_run is True
```

- [ ] **Step 2: Write failing taxonomy tests**

Create `tests/test_taxonomy.py`:

```python
from pathlib import Path

from music_classify.taxonomy import load_taxonomy


def test_taxonomy_has_at_least_50_genres():
    taxonomy = load_taxonomy(Path("genres.yml"))

    assert len(taxonomy.genres) >= 50


def test_alias_lookup_finds_specific_genre():
    taxonomy = load_taxonomy(Path("genres.yml"))

    matches = taxonomy.lookup_alias("jazz-hop")

    assert [genre.name for genre in matches] == ["jazz hiphop"]
```

- [ ] **Step 3: Run tests to verify they fail**

Run:

```bash
python -m pytest tests/test_config.py tests/test_taxonomy.py -v
```

Expected: FAIL with imports missing for `music_classify.config` and `music_classify.taxonomy`.

- [ ] **Step 4: Add config loader**

Create `src/music_classify/config.py`:

```python
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class AppConfig:
    database_path: Path
    taxonomy_path: Path
    liked_fixture_path: Path
    metadata_cache_path: Path
    genre_playlist_prefix: str
    auto_sync_threshold: float
    review_threshold: float
    dry_run: bool


def load_config(path: Path) -> AppConfig:
    data = _load_yaml(path)
    thresholds = data["thresholds"]
    fixtures = data["fixtures"]
    return AppConfig(
        database_path=Path(data["database_path"]),
        taxonomy_path=Path(data["taxonomy_path"]),
        liked_fixture_path=Path(fixtures["liked_songs"]),
        metadata_cache_path=Path(fixtures["metadata_cache"]),
        genre_playlist_prefix=str(data["genre_playlist_prefix"]),
        auto_sync_threshold=float(thresholds["auto_sync"]),
        review_threshold=float(thresholds["review"]),
        dry_run=bool(data["dry_run"]),
    )


def _load_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        loaded = yaml.safe_load(handle)
    if not isinstance(loaded, dict):
        raise ValueError(f"Config file must contain a mapping: {path}")
    return loaded
```

- [ ] **Step 5: Add taxonomy loader**

Create `src/music_classify/taxonomy.py`:

```python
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
```

- [ ] **Step 6: Add config and taxonomy data**

Create `config.example.yml`:

```yaml
database_path: music_classify.db
taxonomy_path: genres.yml
genre_playlist_prefix: "Genre - "
dry_run: true
thresholds:
  auto_sync: 0.72
  review: 0.45
fixtures:
  liked_songs: fixtures/liked_songs.json
  metadata_cache: fixtures/metadata_cache.json
```

Create `genres.yml` with this structure and at least 50 entries:

```yaml
genres:
  - name: house
    playlist_name: "Genre - House"
    family: electronic
    aliases: [house music, classic house]
    negative_tags: []
  - name: jazz hiphop
    playlist_name: "Genre - Jazz Hiphop"
    family: hiphop
    aliases: [jazz-hop, jazz hop, jazz rap, jazzy hip hop]
    negative_tags: [trap metal]
```

Include these canonical names in the file: `house`, `deep house`, `tech house`, `garage`, `breakbeat`, `drum and bass`, `ambient`, `downtempo`, `trip hop`, `idm`, `trance`, `techno`, `electro`, `future garage`, `uk bass`, `dub techno`, `minimal techno`, `disco`, `nu disco`, `synthwave`, `vaporwave`, `jazz hiphop`, `boom bap`, `trap`, `lo-fi hiphop`, `neo soul`, `alternative r&b`, `funk`, `soul`, `post-rock`, `math rock`, `shoegaze`, `dream pop`, `indie rock`, `progressive rock`, `psychedelic rock`, `krautrock`, `noise rock`, `emo`, `post-punk`, `nu jazz`, `acid jazz`, `jazz fusion`, `modal jazz`, `bebop`, `soul jazz`, `new age`, `modern classical`, `minimalism`, `neoclassical`, `soundtrack`, `world fusion`, `folk`, `city pop`, `bossa nova`.

- [ ] **Step 7: Run tests**

Run:

```bash
python -m pytest tests/test_config.py tests/test_taxonomy.py -v
```

Expected: PASS with all config and taxonomy tests passing.

- [ ] **Step 8: Commit**

```bash
git add config.example.yml genres.yml src/music_classify/config.py src/music_classify/taxonomy.py tests/test_config.py tests/test_taxonomy.py
git commit -m "feat: add config and genre taxonomy"
```

---

### Task 3: SQLite State Store

**Files:**
- Create: `src/music_classify/models.py`
- Create: `src/music_classify/state.py`
- Create: `tests/test_state.py`

- [ ] **Step 1: Write failing state tests**

Create `tests/test_state.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
python -m pytest tests/test_state.py -v
```

Expected: FAIL with missing `music_classify.models` and `music_classify.state`.

- [ ] **Step 3: Add shared models**

Create `src/music_classify/models.py`:

```python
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
```

- [ ] **Step 4: Add SQLite state store**

Create `src/music_classify/state.py`:

```python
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
```

- [ ] **Step 5: Run tests**

Run:

```bash
python -m pytest tests/test_state.py -v
```

Expected: PASS with both state tests passing.

- [ ] **Step 6: Commit**

```bash
git add src/music_classify/models.py src/music_classify/state.py tests/test_state.py
git commit -m "feat: add incremental sqlite state"
```

---

### Task 4: Fixture Adapter And Metadata Cache

**Files:**
- Create: `fixtures/liked_songs.json`
- Create: `fixtures/metadata_cache.json`
- Create: `src/music_classify/adapters/base.py`
- Create: `src/music_classify/adapters/fixture.py`
- Create: `src/music_classify/metadata.py`
- Create: `tests/test_metadata.py`

- [ ] **Step 1: Write failing metadata test**

Create `tests/test_metadata.py`:

```python
from pathlib import Path

from music_classify.adapters.fixture import FixtureNeteaseAdapter
from music_classify.metadata import MetadataCache


def test_fixture_adapter_reads_liked_songs():
    adapter = FixtureNeteaseAdapter(Path("fixtures/liked_songs.json"))

    songs = adapter.fetch_liked_songs()

    assert [song.netease_id for song in songs] == [1001, 1002, 1003]


def test_metadata_cache_returns_source_tags():
    cache = MetadataCache(Path("fixtures/metadata_cache.json"))

    tags = cache.get_tags(1001)

    assert [tag.tag for tag in tags] == ["jazz-hop", "downtempo", "instrumental hip-hop"]
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
python -m pytest tests/test_metadata.py -v
```

Expected: FAIL with missing fixture adapter and metadata modules.

- [ ] **Step 3: Add adapter protocol and fixture adapter**

Create `src/music_classify/adapters/base.py`:

```python
from typing import Protocol

from music_classify.models import Song


class NeteaseAdapter(Protocol):
    def fetch_liked_songs(self) -> list[Song]:
        """Return songs from the liked playlist without modifying NetEase state."""
```

Create `src/music_classify/adapters/fixture.py`:

```python
import json
from pathlib import Path
from typing import Any

from music_classify.models import Song


class FixtureNeteaseAdapter:
    def __init__(self, fixture_path: Path):
        self.fixture_path = fixture_path

    def fetch_liked_songs(self) -> list[Song]:
        with self.fixture_path.open("r", encoding="utf-8") as handle:
            loaded = json.load(handle)
        if not isinstance(loaded, list):
            raise ValueError("Liked songs fixture must contain a list")
        return [_parse_song(item) for item in loaded]


def _parse_song(item: dict[str, Any]) -> Song:
    return Song(
        netease_id=int(item["netease_id"]),
        title=str(item["title"]),
        artists=tuple(str(artist) for artist in item["artists"]),
        album=str(item["album"]),
    )
```

- [ ] **Step 4: Add metadata cache**

Create `src/music_classify/metadata.py`:

```python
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
```

- [ ] **Step 5: Add fixture data**

Create `fixtures/liked_songs.json`:

```json
[
  {"netease_id": 1001, "title": "Night Walk", "artists": ["Blue Notes"], "album": "Late City"},
  {"netease_id": 1002, "title": "Afterimage", "artists": ["Signal Hill"], "album": "Long Roads"},
  {"netease_id": 1003, "title": "Glass Tide", "artists": ["Aria Field"], "album": "Still Water"}
]
```

Create `fixtures/metadata_cache.json`:

```json
{
  "1001": [
    {"source": "lastfm", "scope": "track", "tag": "jazz-hop", "weight": 1.0},
    {"source": "lastfm", "scope": "track", "tag": "downtempo", "weight": 0.8},
    {"source": "musicbrainz", "scope": "artist", "tag": "instrumental hip-hop", "weight": 0.5}
  ],
  "1002": [
    {"source": "lastfm", "scope": "track", "tag": "post-rock", "weight": 1.0},
    {"source": "discogs", "scope": "album", "tag": "math rock", "weight": 0.6}
  ],
  "1003": [
    {"source": "lastfm", "scope": "artist", "tag": "ambient", "weight": 0.4}
  ]
}
```

- [ ] **Step 6: Run tests**

Run:

```bash
python -m pytest tests/test_metadata.py -v
```

Expected: PASS with both metadata tests passing.

- [ ] **Step 7: Commit**

```bash
git add fixtures/liked_songs.json fixtures/metadata_cache.json src/music_classify/adapters/base.py src/music_classify/adapters/fixture.py src/music_classify/metadata.py tests/test_metadata.py
git commit -m "feat: add fixture adapter and metadata cache"
```

---

### Task 5: Genre Classifier

**Files:**
- Create: `src/music_classify/classifier.py`
- Create: `tests/test_classifier.py`

- [ ] **Step 1: Write failing classifier tests**

Create `tests/test_classifier.py`:

```python
from pathlib import Path

from music_classify.classifier import GenreClassifier
from music_classify.metadata import MetadataCache
from music_classify.models import ClassificationStatus
from music_classify.taxonomy import load_taxonomy


def test_classifier_returns_multiple_high_confidence_genres():
    taxonomy = load_taxonomy(Path("genres.yml"))
    classifier = GenreClassifier(taxonomy, auto_sync_threshold=0.72, review_threshold=0.45)
    tags = MetadataCache(Path("fixtures/metadata_cache.json")).get_tags(1001)

    decisions = classifier.classify(tags)

    assert [(item.genre, item.status) for item in decisions] == [
        ("jazz hiphop", ClassificationStatus.CLASSIFIED),
        ("downtempo", ClassificationStatus.CLASSIFIED),
    ]


def test_classifier_routes_weak_match_to_review():
    taxonomy = load_taxonomy(Path("genres.yml"))
    classifier = GenreClassifier(taxonomy, auto_sync_threshold=0.72, review_threshold=0.45)
    tags = MetadataCache(Path("fixtures/metadata_cache.json")).get_tags(1003)

    decisions = classifier.classify(tags)

    assert [(item.genre, item.status) for item in decisions] == [
        ("ambient", ClassificationStatus.REVIEW)
    ]
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
python -m pytest tests/test_classifier.py -v
```

Expected: FAIL with missing `music_classify.classifier`.

- [ ] **Step 3: Add classifier implementation**

Create `src/music_classify/classifier.py`:

```python
from collections import defaultdict

from music_classify.models import ClassificationStatus, GenreDecision, SourceTag
from music_classify.taxonomy import Taxonomy


class GenreClassifier:
    def __init__(self, taxonomy: Taxonomy, auto_sync_threshold: float, review_threshold: float):
        self.taxonomy = taxonomy
        self.auto_sync_threshold = auto_sync_threshold
        self.review_threshold = review_threshold

    def classify(self, source_tags: list[SourceTag]) -> list[GenreDecision]:
        scores: dict[str, float] = defaultdict(float)
        reasons: dict[str, list[str]] = defaultdict(list)

        for tag in source_tags:
            for genre in self.taxonomy.lookup_alias(tag.tag):
                contribution = self._score_tag(tag)
                scores[genre.name] += contribution
                reasons[genre.name].append(
                    f"{tag.source}:{tag.scope}:{tag.tag} contributed {contribution:.2f}"
                )

        decisions = [
            GenreDecision(
                genre=genre,
                score=min(score, 1.0),
                status=self._status_for(min(score, 1.0)),
                reasons=tuple(reasons[genre]),
            )
            for genre, score in scores.items()
            if score >= self.review_threshold
        ]
        return sorted(decisions, key=lambda item: (-item.score, item.genre))

    def _score_tag(self, tag: SourceTag) -> float:
        scope_multiplier = {
            "track": 0.82,
            "album": 0.68,
            "artist": 0.48,
        }.get(tag.scope, 0.40)
        return tag.weight * scope_multiplier

    def _status_for(self, score: float) -> ClassificationStatus:
        if score >= self.auto_sync_threshold:
            return ClassificationStatus.CLASSIFIED
        return ClassificationStatus.REVIEW
```

- [ ] **Step 4: Run classifier tests**

Run:

```bash
python -m pytest tests/test_classifier.py -v
```

Expected: PASS with both classifier tests passing.

- [ ] **Step 5: Run related tests**

Run:

```bash
python -m pytest tests/test_taxonomy.py tests/test_metadata.py tests/test_classifier.py -v
```

Expected: PASS with taxonomy, metadata, and classifier tests passing.

- [ ] **Step 6: Commit**

```bash
git add src/music_classify/classifier.py tests/test_classifier.py
git commit -m "feat: add explainable genre classifier"
```

---

### Task 6: Dry-Run Pipeline And Report

**Files:**
- Create: `src/music_classify/pipeline.py`
- Create: `src/music_classify/report.py`
- Create: `src/music_classify/cli.py`
- Create: `tests/test_pipeline.py`

- [ ] **Step 1: Write failing pipeline test**

Create `tests/test_pipeline.py`:

```python
from pathlib import Path

from music_classify.adapters.fixture import FixtureNeteaseAdapter
from music_classify.classifier import GenreClassifier
from music_classify.metadata import MetadataCache
from music_classify.pipeline import DryRunPipeline
from music_classify.state import StateStore
from music_classify.taxonomy import load_taxonomy


def test_pipeline_only_processes_new_songs(tmp_path: Path):
    taxonomy = load_taxonomy(Path("genres.yml"))
    pipeline = DryRunPipeline(
        adapter=FixtureNeteaseAdapter(Path("fixtures/liked_songs.json")),
        store=StateStore(tmp_path / "state.db"),
        metadata=MetadataCache(Path("fixtures/metadata_cache.json")),
        classifier=GenreClassifier(taxonomy, auto_sync_threshold=0.72, review_threshold=0.45),
    )

    first = pipeline.run()
    second = pipeline.run()

    assert first.new_song_count == 3
    assert second.new_song_count == 0
    assert [item.song.netease_id for item in first.auto_sync_items] == [1001, 1001, 1002]
    assert [item.song.netease_id for item in first.review_items] == [1003]
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
python -m pytest tests/test_pipeline.py -v
```

Expected: FAIL with missing `music_classify.pipeline`.

- [ ] **Step 3: Add pipeline**

Create `src/music_classify/pipeline.py`:

```python
from dataclasses import dataclass

from music_classify.adapters.base import NeteaseAdapter
from music_classify.classifier import GenreClassifier
from music_classify.metadata import MetadataCache
from music_classify.models import ClassificationStatus, GenreDecision, Song
from music_classify.state import StateStore


@dataclass(frozen=True)
class PlannedPlaylistAddition:
    song: Song
    decision: GenreDecision


@dataclass(frozen=True)
class DryRunResult:
    new_song_count: int
    auto_sync_items: tuple[PlannedPlaylistAddition, ...]
    review_items: tuple[PlannedPlaylistAddition, ...]


class DryRunPipeline:
    def __init__(
        self,
        adapter: NeteaseAdapter,
        store: StateStore,
        metadata: MetadataCache,
        classifier: GenreClassifier,
    ):
        self.adapter = adapter
        self.store = store
        self.metadata = metadata
        self.classifier = classifier

    def run(self) -> DryRunResult:
        self.store.initialize()
        liked_songs = self.adapter.fetch_liked_songs()
        new_songs = self.store.insert_new_liked_songs(liked_songs)

        auto_sync: list[PlannedPlaylistAddition] = []
        review: list[PlannedPlaylistAddition] = []

        for song in new_songs:
            decisions = self.classifier.classify(self.metadata.get_tags(song.netease_id))
            for decision in decisions:
                item = PlannedPlaylistAddition(song=song, decision=decision)
                if decision.status == ClassificationStatus.CLASSIFIED:
                    auto_sync.append(item)
                else:
                    review.append(item)

        return DryRunResult(
            new_song_count=len(new_songs),
            auto_sync_items=tuple(auto_sync),
            review_items=tuple(review),
        )
```

- [ ] **Step 4: Add report renderer**

Create `src/music_classify/report.py`:

```python
from music_classify.pipeline import DryRunResult


def render_dry_run_report(result: DryRunResult) -> str:
    lines = [
        "Music Classify dry-run report",
        f"New songs: {result.new_song_count}",
        "",
        "Planned playlist additions:",
    ]
    if result.auto_sync_items:
        for item in result.auto_sync_items:
            lines.append(
                f"- {item.song.title} / {', '.join(item.song.artists)} -> "
                f"{item.decision.genre} ({item.decision.score:.2f})"
            )
    else:
        lines.append("- none")

    lines.extend(["", "Needs review:"])
    if result.review_items:
        for item in result.review_items:
            lines.append(
                f"- {item.song.title} / {', '.join(item.song.artists)} -> "
                f"{item.decision.genre} ({item.decision.score:.2f})"
            )
    else:
        lines.append("- none")
    return "\n".join(lines)
```

- [ ] **Step 5: Add CLI**

Create `src/music_classify/cli.py`:

```python
import argparse
from pathlib import Path

from music_classify.adapters.fixture import FixtureNeteaseAdapter
from music_classify.classifier import GenreClassifier
from music_classify.config import load_config
from music_classify.metadata import MetadataCache
from music_classify.pipeline import DryRunPipeline
from music_classify.report import render_dry_run_report
from music_classify.state import StateStore
from music_classify.taxonomy import load_taxonomy


def main() -> None:
    parser = argparse.ArgumentParser(prog="music-classify")
    subparsers = parser.add_subparsers(dest="command", required=True)
    dry_run = subparsers.add_parser("dry-run")
    dry_run.add_argument("--config", type=Path, default=Path("config.example.yml"))
    args = parser.parse_args()

    if args.command == "dry-run":
        config = load_config(args.config)
        taxonomy = load_taxonomy(config.taxonomy_path)
        pipeline = DryRunPipeline(
            adapter=FixtureNeteaseAdapter(config.liked_fixture_path),
            store=StateStore(config.database_path),
            metadata=MetadataCache(config.metadata_cache_path),
            classifier=GenreClassifier(
                taxonomy,
                auto_sync_threshold=config.auto_sync_threshold,
                review_threshold=config.review_threshold,
            ),
        )
        print(render_dry_run_report(pipeline.run()))
```

- [ ] **Step 6: Run pipeline tests**

Run:

```bash
python -m pytest tests/test_pipeline.py -v
```

Expected: PASS with the pipeline test passing.

- [ ] **Step 7: Run CLI dry-run**

Run:

```bash
rm -f music_classify.db
python -m music_classify.cli dry-run --config config.example.yml
```

Expected output includes:

```text
Music Classify dry-run report
New songs: 3
Planned playlist additions:
- Night Walk / Blue Notes -> jazz hiphop
- Night Walk / Blue Notes -> downtempo
- Afterimage / Signal Hill -> post-rock
Needs review:
- Glass Tide / Aria Field -> ambient
```

- [ ] **Step 8: Run full test suite and lint**

Run:

```bash
python -m pytest -v
python -m ruff check .
```

Expected: all tests pass and Ruff reports `All checks passed!`.

- [ ] **Step 9: Commit**

```bash
git add src/music_classify/pipeline.py src/music_classify/report.py src/music_classify/cli.py tests/test_pipeline.py
git commit -m "feat: add dry-run classification pipeline"
```

---

## Final Verification

After all tasks are implemented, run:

```bash
rm -f music_classify.db
python -m pytest -v
python -m ruff check .
python -m music_classify.cli dry-run --config config.example.yml
python -m music_classify.cli dry-run --config config.example.yml
```

Expected results:

- The test suite passes.
- Ruff reports no lint errors.
- The first dry-run reports `New songs: 3`.
- The second dry-run reports `New songs: 0`.
- No command modifies a NetEase playlist because the MVP only uses the fixture adapter.

## Follow-On Plans

After this MVP is verified, write separate implementation plans for:

- Live NetEase QR login and liked playlist reads.
- Live metadata collectors for Last.fm, MusicBrainz, and Discogs.
- Guarded playlist creation and idempotent playlist additions.
- Local review UI for low-confidence songs.
- Daily local scheduling.
