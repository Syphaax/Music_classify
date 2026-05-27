# MusicBrainz Metadata Collector Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a metadata collector architecture and a MusicBrainz-backed collector that can provide source tags for newly liked songs without changing the dry-run classification pipeline.

**Architecture:** Introduce a `MetadataCollector` protocol and keep the existing JSON cache as `CacheMetadataCollector`. Add `MusicBrainzMetadataCollector` behind the same protocol, selected from config by the CLI. The pipeline continues to request `SourceTag` values from a collector and remains independent of the specific metadata source.

**Tech Stack:** Python 3.11+, standard-library `urllib.request`, PyYAML, pytest, Ruff, standard-library `http.server` test doubles.

---

## Scope

This plan implements collector selection and MusicBrainz recording search parsing. It does not add Last.fm or Discogs live calls, require API keys, download audio, or modify any NetEase playlist.

MusicBrainz is used as a read-only metadata source. Live calls are not run in tests; tests use a local HTTP server and fixture payloads.

## File Structure

- Modify `config.example.yml`: add metadata provider settings.
- Modify `src/music_classify/config.py`: parse metadata provider settings.
- Modify `src/music_classify/metadata.py`: add collector protocol, cache collector alias, and factory-friendly interface.
- Create `src/music_classify/musicbrainz.py`: MusicBrainz HTTP client and collector.
- Modify `src/music_classify/cli.py`: build metadata collector from config.
- Modify `README.md`: document MusicBrainz metadata mode.
- Create `tests/test_config_metadata.py`: config parsing tests.
- Create `tests/test_metadata_factory.py`: CLI metadata collector selection tests.
- Create `tests/test_musicbrainz_collector.py`: MusicBrainz collector parsing tests.

---

### Task 1: Metadata Provider Config

**Files:**
- Modify: `config.example.yml`
- Modify: `src/music_classify/config.py`
- Create: `tests/test_config_metadata.py`

- [ ] **Step 1: Write failing config tests**

Create `tests/test_config_metadata.py`:

```python
from pathlib import Path

from music_classify.config import load_config


def test_metadata_config_defaults_to_cache():
    config = load_config(Path("config.example.yml"))

    assert config.metadata_provider == "cache"
    assert config.musicbrainz_base_url == "https://musicbrainz.org/ws/2"
    assert config.musicbrainz_user_agent == "MusicClassify/0.1.0"


def test_metadata_config_accepts_musicbrainz(tmp_path: Path):
    config_path = tmp_path / "config.yml"
    config_path.write_text(
        "\n".join(
            [
                "database_path: music_classify.db",
                "taxonomy_path: genres.yml",
                'genre_playlist_prefix: "Genre - "',
                "dry_run: true",
                "adapter:",
                "  mode: fixture",
                "thresholds:",
                "  auto_sync: 0.72",
                "  review: 0.45",
                "fixtures:",
                "  liked_songs: fixtures/liked_songs.json",
                "  metadata_cache: fixtures/metadata_cache.json",
                "metadata:",
                "  provider: musicbrainz",
                "  musicbrainz:",
                "    base_url: http://127.0.0.1:4000/ws/2",
                "    user_agent: TestAgent/1.0",
            ]
        ),
        encoding="utf-8",
    )

    config = load_config(config_path)

    assert config.metadata_provider == "musicbrainz"
    assert config.musicbrainz_base_url == "http://127.0.0.1:4000/ws/2"
    assert config.musicbrainz_user_agent == "TestAgent/1.0"
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
.venv/bin/python -m pytest tests/test_config_metadata.py -v
```

Expected: FAIL with missing metadata config attributes.

- [ ] **Step 3: Add metadata fields to config**

Modify `AppConfig` in `src/music_classify/config.py` to include:

```python
    metadata_provider: str
    musicbrainz_base_url: str
    musicbrainz_user_agent: str
```

Inside `load_config`, add:

```python
    metadata = data.get("metadata", {})
    musicbrainz = metadata.get("musicbrainz", {})
```

Return:

```python
        metadata_provider=str(metadata.get("provider", "cache")),
        musicbrainz_base_url=str(
            musicbrainz.get("base_url", "https://musicbrainz.org/ws/2")
        ),
        musicbrainz_user_agent=str(
            musicbrainz.get("user_agent", "MusicClassify/0.1.0")
        ),
```

- [ ] **Step 4: Update example config**

Add to `config.example.yml`:

```yaml
metadata:
  provider: cache
  musicbrainz:
    base_url: https://musicbrainz.org/ws/2
    user_agent: MusicClassify/0.1.0
```

- [ ] **Step 5: Run config tests**

Run:

```bash
.venv/bin/python -m pytest tests/test_config.py tests/test_config_metadata.py -v
```

Expected: PASS with all config tests passing.

- [ ] **Step 6: Commit**

```bash
git add config.example.yml src/music_classify/config.py tests/test_config_metadata.py
git commit -m "feat: add metadata provider config"
```

---

### Task 2: Metadata Collector Protocol And CLI Factory

**Files:**
- Modify: `src/music_classify/metadata.py`
- Modify: `src/music_classify/pipeline.py`
- Modify: `src/music_classify/cli.py`
- Create: `tests/test_metadata_factory.py`

- [ ] **Step 1: Write failing factory tests**

Create `tests/test_metadata_factory.py`:

```python
from pathlib import Path

from music_classify.cli import build_metadata_collector
from music_classify.config import AppConfig
from music_classify.metadata import CacheMetadataCollector


def _config(provider: str) -> AppConfig:
    return AppConfig(
        database_path=Path("music_classify.db"),
        taxonomy_path=Path("genres.yml"),
        liked_fixture_path=Path("fixtures/liked_songs.json"),
        metadata_cache_path=Path("fixtures/metadata_cache.json"),
        genre_playlist_prefix="Genre - ",
        auto_sync_threshold=0.72,
        review_threshold=0.45,
        dry_run=True,
        adapter_mode="fixture",
        netease_base_url="http://127.0.0.1:3000",
        netease_request_timeout_seconds=10.0,
        metadata_provider=provider,
        musicbrainz_base_url="https://musicbrainz.org/ws/2",
        musicbrainz_user_agent="MusicClassify/0.1.0",
    )


def test_build_metadata_collector_returns_cache_collector():
    collector = build_metadata_collector(_config("cache"))

    assert isinstance(collector, CacheMetadataCollector)


def test_build_metadata_collector_rejects_unknown_provider():
    try:
        build_metadata_collector(_config("unknown"))
    except ValueError as error:
        assert "Unsupported metadata provider" in str(error)
    else:
        raise AssertionError("Expected ValueError")
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
.venv/bin/python -m pytest tests/test_metadata_factory.py -v
```

Expected: FAIL with missing `build_metadata_collector` or missing `CacheMetadataCollector`.

- [ ] **Step 3: Add collector protocol and cache collector alias**

Modify `src/music_classify/metadata.py`:

```python
from typing import Any, Protocol
```

Add:

```python
class MetadataCollector(Protocol):
    def get_tags(self, song: Song) -> list[SourceTag]:
        pass
```

Rename `MetadataCache` to `CacheMetadataCollector`, and keep backward compatibility:

```python
MetadataCache = CacheMetadataCollector
```

Change `get_tags` to accept either a `Song` or `int`:

```python
    def get_tags(self, song: Song | int) -> list[SourceTag]:
        netease_id = song.netease_id if isinstance(song, Song) else song
        entries = self._data.get(str(netease_id), [])
```

- [ ] **Step 4: Update pipeline to pass full song**

Modify `src/music_classify/pipeline.py` imports and type hints:

```python
from music_classify.metadata import MetadataCollector
```

Change constructor argument:

```python
        metadata: MetadataCollector,
```

Change the run loop:

```python
            decisions = self.classifier.classify(self.metadata.get_tags(song))
```

- [ ] **Step 5: Add CLI metadata factory**

Modify `src/music_classify/cli.py` imports:

```python
from music_classify.metadata import CacheMetadataCollector, MetadataCollector
```

Add:

```python
def build_metadata_collector(config: AppConfig) -> MetadataCollector:
    if config.metadata_provider == "cache":
        return CacheMetadataCollector(config.metadata_cache_path)
    raise ValueError(f"Unsupported metadata provider: {config.metadata_provider}")
```

Update pipeline construction:

```python
            metadata=build_metadata_collector(config),
```

- [ ] **Step 6: Run metadata factory and existing pipeline tests**

Run:

```bash
.venv/bin/python -m pytest tests/test_metadata_factory.py tests/test_metadata.py tests/test_pipeline.py -v
```

Expected: PASS with metadata factory, cache collector, and pipeline tests passing.

- [ ] **Step 7: Commit**

```bash
git add src/music_classify/metadata.py src/music_classify/pipeline.py src/music_classify/cli.py tests/test_metadata_factory.py
git commit -m "feat: add metadata collector factory"
```

---

### Task 3: MusicBrainz Collector

**Files:**
- Create: `src/music_classify/musicbrainz.py`
- Modify: `src/music_classify/cli.py`
- Create: `tests/test_musicbrainz_collector.py`

- [ ] **Step 1: Write failing MusicBrainz collector tests**

Create `tests/test_musicbrainz_collector.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
.venv/bin/python -m pytest tests/test_musicbrainz_collector.py -v
```

Expected: FAIL with missing `music_classify.musicbrainz`.

- [ ] **Step 3: Add MusicBrainz client and collector**

Create `src/music_classify/musicbrainz.py`:

```python
import json
from typing import Any, Protocol
from urllib.parse import quote, urlencode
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
```

- [ ] **Step 4: Connect MusicBrainz provider in CLI**

Modify `src/music_classify/cli.py` imports:

```python
from music_classify.musicbrainz import MusicBrainzHttpClient, MusicBrainzMetadataCollector
```

Update `build_metadata_collector`:

```python
    if config.metadata_provider == "musicbrainz":
        return MusicBrainzMetadataCollector(
            MusicBrainzHttpClient(
                config.musicbrainz_base_url,
                user_agent=config.musicbrainz_user_agent,
                timeout_seconds=config.netease_request_timeout_seconds,
            )
        )
```

- [ ] **Step 5: Extend factory test for MusicBrainz**

Modify `tests/test_metadata_factory.py` imports:

```python
from music_classify.musicbrainz import MusicBrainzMetadataCollector
```

Add:

```python
def test_build_metadata_collector_returns_musicbrainz_collector():
    collector = build_metadata_collector(_config("musicbrainz"))

    assert isinstance(collector, MusicBrainzMetadataCollector)
```

- [ ] **Step 6: Run MusicBrainz tests**

Run:

```bash
.venv/bin/python -m pytest tests/test_musicbrainz_collector.py tests/test_metadata_factory.py -v
```

Expected: PASS with MusicBrainz collector and factory tests passing.

- [ ] **Step 7: Commit**

```bash
git add src/music_classify/musicbrainz.py src/music_classify/cli.py tests/test_musicbrainz_collector.py tests/test_metadata_factory.py
git commit -m "feat: add musicbrainz metadata collector"
```

---

### Task 4: Documentation And Verification

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Update README**

Add a metadata provider section:

```markdown
## Metadata Providers

The default metadata provider is the local fixture cache:

```yaml
metadata:
  provider: cache
```

To use MusicBrainz for read-only recording tag lookup:

```yaml
metadata:
  provider: musicbrainz
  musicbrainz:
    base_url: https://musicbrainz.org/ws/2
    user_agent: MusicClassify/0.1.0
```

MusicBrainz does not require an API key for this lookup, but requests should identify the client with a clear `user_agent`. Live metadata lookups are read-only and do not modify NetEase playlists.
```

- [ ] **Step 2: Run full verification**

Run:

```bash
rm -f music_classify.db
.venv/bin/python -m pytest -v
.venv/bin/python -m ruff check .
.venv/bin/python -m music_classify.cli dry-run --config config.example.yml
.venv/bin/python -m music_classify.cli dry-run --config config.example.yml
git status --short --branch
```

Expected results:

- The test suite passes.
- Ruff reports `All checks passed!`.
- The first dry-run reports `New songs: 3`.
- The second dry-run reports `New songs: 0`.
- Git status only shows README before the task commit.

- [ ] **Step 3: Commit**

```bash
git add README.md
git commit -m "docs: document metadata providers"
```

---

## Final Verification

After all tasks are implemented, run:

```bash
rm -f music_classify.db
.venv/bin/python -m pytest -v
.venv/bin/python -m ruff check .
.venv/bin/python -m music_classify.cli dry-run --config config.example.yml
.venv/bin/python -m music_classify.cli dry-run --config config.example.yml
git status --short --branch
```

Expected results:

- All tests pass.
- Ruff reports `All checks passed!`.
- Fixture metadata cache remains the default provider.
- The first dry-run reports `New songs: 3`.
- The second dry-run reports `New songs: 0`.
- The working tree is clean.
