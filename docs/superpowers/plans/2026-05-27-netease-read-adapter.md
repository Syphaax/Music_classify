# NetEase Read-Only Adapter Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a read-only adapter that connects to a locally running NeteaseCloudMusicApi-compatible HTTP service, discovers the current user, reads the liked song IDs, fetches liked playlist tracks, and feeds them into the existing dry-run classifier without modifying any NetEase playlist.

**Architecture:** Keep the current fixture-based MVP intact and add a second adapter implementation, `HttpNeteaseAdapter`, behind the existing `NeteaseAdapter` protocol. Configuration selects `fixture` or `netease_http`; the CLI constructs the selected adapter and the pipeline remains unchanged.

**Tech Stack:** Python 3.11+, standard-library `urllib.request`, SQLite, PyYAML, pytest, Ruff, standard-library `http.server` test doubles.

---

## Scope

This plan implements read-only live NetEase access through a local API service compatible with NeteaseCloudMusicApi. It does not start the Node.js service, perform QR login inside Python, create playlists, add songs to playlists, delete songs, or modify the original liked playlist.

The user is responsible for running the compatible API service locally, such as:

```bash
npx NeteaseCloudMusicApi
```

The Python tool will call that service at `http://127.0.0.1:3000` by default.

## File Structure

- Modify `config.example.yml`: add adapter mode and NetEase HTTP settings.
- Modify `src/music_classify/config.py`: parse adapter mode and HTTP settings.
- Create `src/music_classify/netease_http.py`: small JSON HTTP client.
- Create `src/music_classify/adapters/netease_http.py`: read-only adapter.
- Modify `src/music_classify/cli.py`: select fixture or NetEase HTTP adapter.
- Modify `README.md`: document local API service setup and dry-run command.
- Create `tests/test_netease_http_client.py`: HTTP client tests with local test server.
- Create `tests/test_netease_http_adapter.py`: adapter parsing and safety tests.
- Create `tests/test_cli_adapter_selection.py`: config-based adapter selection tests.

---

### Task 1: Config Support For Adapter Modes

**Files:**
- Modify: `config.example.yml`
- Modify: `src/music_classify/config.py`
- Create: `tests/test_config_adapter.py`

- [ ] **Step 1: Write failing config tests**

Create `tests/test_config_adapter.py`:

```python
from pathlib import Path

from music_classify.config import load_config


def test_fixture_adapter_config_defaults():
    config = load_config(Path("config.example.yml"))

    assert config.adapter_mode == "fixture"
    assert config.netease_base_url == "http://127.0.0.1:3000"
    assert config.netease_request_timeout_seconds == 10.0


def test_netease_http_adapter_config(tmp_path: Path):
    config_path = tmp_path / "config.yml"
    config_path.write_text(
        "\n".join(
            [
                "database_path: music_classify.db",
                "taxonomy_path: genres.yml",
                'genre_playlist_prefix: "Genre - "',
                "dry_run: true",
                "adapter:",
                "  mode: netease_http",
                "  netease_http:",
                "    base_url: http://127.0.0.1:4000",
                "    request_timeout_seconds: 2.5",
                "thresholds:",
                "  auto_sync: 0.72",
                "  review: 0.45",
                "fixtures:",
                "  liked_songs: fixtures/liked_songs.json",
                "  metadata_cache: fixtures/metadata_cache.json",
            ]
        ),
        encoding="utf-8",
    )

    config = load_config(config_path)

    assert config.adapter_mode == "netease_http"
    assert config.netease_base_url == "http://127.0.0.1:4000"
    assert config.netease_request_timeout_seconds == 2.5
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
.venv/bin/python -m pytest tests/test_config_adapter.py -v
```

Expected: FAIL with `AttributeError` for missing adapter config fields.

- [ ] **Step 3: Add adapter fields to config**

Modify `src/music_classify/config.py` so `AppConfig` includes:

```python
    adapter_mode: str
    netease_base_url: str
    netease_request_timeout_seconds: float
```

Inside `load_config`, add:

```python
    adapter = data.get("adapter", {})
    netease_http = adapter.get("netease_http", {})
```

Return these fields:

```python
        adapter_mode=str(adapter.get("mode", "fixture")),
        netease_base_url=str(netease_http.get("base_url", "http://127.0.0.1:3000")),
        netease_request_timeout_seconds=float(
            netease_http.get("request_timeout_seconds", 10.0)
        ),
```

Keep all existing config fields unchanged.

- [ ] **Step 4: Update example config**

Modify `config.example.yml` to include:

```yaml
adapter:
  mode: fixture
  netease_http:
    base_url: http://127.0.0.1:3000
    request_timeout_seconds: 10.0
```

- [ ] **Step 5: Run config tests**

Run:

```bash
.venv/bin/python -m pytest tests/test_config.py tests/test_config_adapter.py -v
```

Expected: PASS with all config tests passing.

- [ ] **Step 6: Commit**

```bash
git add config.example.yml src/music_classify/config.py tests/test_config_adapter.py
git commit -m "feat: add adapter mode config"
```

---

### Task 2: NetEase HTTP JSON Client

**Files:**
- Create: `src/music_classify/netease_http.py`
- Create: `tests/test_netease_http_client.py`

- [ ] **Step 1: Write failing HTTP client tests**

Create `tests/test_netease_http_client.py`:

```python
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

import pytest

from music_classify.netease_http import NeteaseHttpClient, NeteaseHttpError


class JsonHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/ok?timestamp=1":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"code": 200, "value": "yes"}).encode())
            return
        if self.path == "/bad-status?timestamp=1":
            self.send_response(503)
            self.end_headers()
            self.wfile.write(b"unavailable")
            return
        self.send_response(404)
        self.end_headers()

    def log_message(self, format, *args):
        return


@pytest.fixture
def server():
    httpd = HTTPServer(("127.0.0.1", 0), JsonHandler)
    thread = Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{httpd.server_port}"
    finally:
        httpd.shutdown()
        thread.join()


def test_get_json_returns_decoded_payload(server):
    client = NeteaseHttpClient(server, timeout_seconds=2)

    assert client.get_json("/ok", {"timestamp": 1}) == {"code": 200, "value": "yes"}


def test_get_json_raises_for_http_error(server):
    client = NeteaseHttpClient(server, timeout_seconds=2)

    with pytest.raises(NeteaseHttpError, match="HTTP 503"):
        client.get_json("/bad-status", {"timestamp": 1})
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
.venv/bin/python -m pytest tests/test_netease_http_client.py -v
```

Expected: FAIL with missing `music_classify.netease_http`.

- [ ] **Step 3: Add HTTP client**

Create `src/music_classify/netease_http.py`:

```python
import json
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class NeteaseHttpError(RuntimeError):
    pass


class NeteaseHttpClient:
    def __init__(self, base_url: str, timeout_seconds: float):
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def get_json(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        url = self._url(path, params or {})
        request = Request(url, method="GET")
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                body = response.read().decode("utf-8")
        except HTTPError as error:
            raise NeteaseHttpError(f"HTTP {error.code} for {url}") from error
        except URLError as error:
            raise NeteaseHttpError(f"Could not connect to NetEase API service: {error}") from error

        decoded = json.loads(body)
        if not isinstance(decoded, dict):
            raise NeteaseHttpError(f"Expected JSON object from {url}")
        return decoded

    def _url(self, path: str, params: dict[str, Any]) -> str:
        normalized_path = path if path.startswith("/") else f"/{path}"
        if not params:
            return f"{self.base_url}{normalized_path}"
        return f"{self.base_url}{normalized_path}?{urlencode(params)}"
```

- [ ] **Step 4: Run HTTP client tests**

Run:

```bash
.venv/bin/python -m pytest tests/test_netease_http_client.py -v
```

Expected: PASS with both HTTP client tests passing.

- [ ] **Step 5: Commit**

```bash
git add src/music_classify/netease_http.py tests/test_netease_http_client.py
git commit -m "feat: add netease http client"
```

---

### Task 3: Read-Only NetEase Adapter

**Files:**
- Create: `src/music_classify/adapters/netease_http.py`
- Create: `tests/test_netease_http_adapter.py`

- [ ] **Step 1: Write failing adapter tests**

Create `tests/test_netease_http_adapter.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
.venv/bin/python -m pytest tests/test_netease_http_adapter.py -v
```

Expected: FAIL with missing `music_classify.adapters.netease_http`.

- [ ] **Step 3: Add adapter**

Create `src/music_classify/adapters/netease_http.py`:

```python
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
```

- [ ] **Step 4: Run adapter tests**

Run:

```bash
.venv/bin/python -m pytest tests/test_netease_http_adapter.py -v
```

Expected: PASS with both adapter tests passing.

- [ ] **Step 5: Commit**

```bash
git add src/music_classify/adapters/netease_http.py tests/test_netease_http_adapter.py
git commit -m "feat: add read-only netease adapter"
```

---

### Task 4: CLI Adapter Selection

**Files:**
- Modify: `src/music_classify/cli.py`
- Create: `tests/test_cli_adapter_selection.py`

- [ ] **Step 1: Write failing CLI adapter selection tests**

Create `tests/test_cli_adapter_selection.py`:

```python
from music_classify.adapters.fixture import FixtureNeteaseAdapter
from music_classify.adapters.netease_http import HttpNeteaseAdapter
from music_classify.cli import build_adapter
from music_classify.config import AppConfig


def _config(mode: str) -> AppConfig:
    return AppConfig(
        database_path="music_classify.db",
        taxonomy_path="genres.yml",
        liked_fixture_path="fixtures/liked_songs.json",
        metadata_cache_path="fixtures/metadata_cache.json",
        genre_playlist_prefix="Genre - ",
        auto_sync_threshold=0.72,
        review_threshold=0.45,
        dry_run=True,
        adapter_mode=mode,
        netease_base_url="http://127.0.0.1:3000",
        netease_request_timeout_seconds=10.0,
    )


def test_build_adapter_returns_fixture_adapter():
    assert isinstance(build_adapter(_config("fixture")), FixtureNeteaseAdapter)


def test_build_adapter_returns_netease_http_adapter():
    assert isinstance(build_adapter(_config("netease_http")), HttpNeteaseAdapter)


def test_build_adapter_rejects_unknown_mode():
    try:
        build_adapter(_config("unknown"))
    except ValueError as error:
        assert "Unsupported adapter mode" in str(error)
    else:
        raise AssertionError("Expected ValueError")
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
.venv/bin/python -m pytest tests/test_cli_adapter_selection.py -v
```

Expected: FAIL with missing `build_adapter`.

- [ ] **Step 3: Add adapter factory to CLI**

Modify `src/music_classify/cli.py` imports:

```python
from music_classify.adapters.base import NeteaseAdapter
from music_classify.adapters.netease_http import HttpNeteaseAdapter
from music_classify.netease_http import NeteaseHttpClient
```

Add this function:

```python
def build_adapter(config: AppConfig) -> NeteaseAdapter:
    if config.adapter_mode == "fixture":
        return FixtureNeteaseAdapter(config.liked_fixture_path)
    if config.adapter_mode == "netease_http":
        return HttpNeteaseAdapter(
            NeteaseHttpClient(
                config.netease_base_url,
                timeout_seconds=config.netease_request_timeout_seconds,
            )
        )
    raise ValueError(f"Unsupported adapter mode: {config.adapter_mode}")
```

Update pipeline construction to use:

```python
            adapter=build_adapter(config),
```

- [ ] **Step 4: Run CLI adapter selection tests**

Run:

```bash
.venv/bin/python -m pytest tests/test_cli_adapter_selection.py -v
```

Expected: PASS with all adapter selection tests passing.

- [ ] **Step 5: Run existing CLI dry-run**

Run:

```bash
rm -f music_classify.db
.venv/bin/python -m music_classify.cli dry-run --config config.example.yml
```

Expected output includes `New songs: 3`, proving fixture mode remains the default.

- [ ] **Step 6: Commit**

```bash
git add src/music_classify/cli.py tests/test_cli_adapter_selection.py
git commit -m "feat: select netease adapter from config"
```

---

### Task 5: Documentation And Verification

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Update README**

Add a "Read from NetEase" section:

```markdown
## Read From NetEase

The live adapter expects a locally running NeteaseCloudMusicApi-compatible HTTP service.

```bash
npx NeteaseCloudMusicApi
```

Keep the service running, log in through its QR flow according to that project's docs, then create a local config that switches the adapter:

```yaml
adapter:
  mode: netease_http
  netease_http:
    base_url: http://127.0.0.1:3000
    request_timeout_seconds: 10.0
```

Then run:

```bash
music-classify dry-run --config config.local.yml
```

This mode reads account, liked song IDs, and song details. It does not create playlists, add songs, delete songs, or modify the original liked playlist.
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
- Git status only shows the README change before the task commit.

- [ ] **Step 3: Commit**

```bash
git add README.md
git commit -m "docs: document netease read adapter"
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
- Fixture mode remains default and reports `New songs: 3` on the first run.
- The second dry-run reports `New songs: 0`.
- The working tree is clean.
