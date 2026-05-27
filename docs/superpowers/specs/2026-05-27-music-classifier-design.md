# NetEase Liked Music Genre Classifier Design

## Goal

Build a local tool that classifies songs from the user's NetEase Cloud Music "Liked Music" library into genre-based playlists without changing the original liked playlist.

The first version runs on the user's Mac, logs in through a NetEase web or QR session, checks for newly liked songs, classifies only songs that have not been processed before, and adds high-confidence matches to one or more genre playlists. Low-confidence matches go to a review queue.

## Non-Goals

- Do not modify, delete, reorder, or remove songs from the original "Liked Music" playlist.
- Do not reclassify the full library on every run.
- Do not download or analyze audio in the first version.
- Do not run as a hosted web service in the first version.
- Do not require the user to provide a fixed genre list before first use.

## User Choices Captured

- Runtime: local script or local desktop-style tool.
- NetEase access: QR or web login session.
- Classification source: external music metadata sites plus local rules.
- Sync mode: high-confidence automatic playlist updates; low-confidence manual review.
- Incremental behavior: avoid reprocessing the existing library of about 5,000 songs.
- Playlist model: a song may belong to multiple genre playlists.
- Genre taxonomy: ship with an editable built-in taxonomy of 50-80 genres.

## Architecture

The system is split into five modules:

1. `NeteaseAdapter`
   - Handles QR/web login.
   - Reads the user's liked playlist.
   - Creates or finds genre playlists.
   - Adds songs to generated genre playlists.
   - Treats the liked playlist as read-only.

2. `LocalStateStore`
   - Uses SQLite for durable local state.
   - Stores NetEase song IDs, title, artists, album, first seen time, last seen time, classification status, genre decisions, review decisions, source metadata, and playlist sync state.
   - Enables incremental runs by comparing current liked song IDs with stored song IDs.

3. `MetadataCollector`
   - Looks up song, artist, and album metadata from external music sources.
   - First-version target sources are Last.fm, MusicBrainz, and Discogs where API access and terms permit.
   - Stores raw source tags and source references for traceability.

4. `GenreClassifier`
   - Maps external tags and metadata to the local editable genre taxonomy.
   - Supports multiple genres per song.
   - Produces a confidence score per genre.
   - Applies thresholds for automatic sync versus review.

5. `ReviewQueue`
   - Lists songs whose classification confidence is below the automatic threshold or whose genres conflict.
   - Allows the user to confirm, add, remove, or ignore genres.
   - Writes confirmed decisions back to SQLite.

## Data Flow

1. The user runs the tool manually or through a daily local schedule.
2. `NeteaseAdapter` authenticates with an existing local session or asks the user to scan/login.
3. The tool fetches the liked playlist song IDs and minimal metadata.
4. `LocalStateStore` compares fetched IDs against stored IDs.
5. Existing processed songs are skipped.
6. New songs are inserted with status `new`.
7. `MetadataCollector` gathers external tags and references for new songs.
8. `GenreClassifier` maps source tags to local genres and scores each match.
9. High-confidence matches are added to corresponding genre playlists.
10. Low-confidence or conflicting matches are placed in the review queue.
11. Sync results and failures are recorded so retries do not affect already successful work.

## Incremental Processing

The primary key for incremental behavior is the NetEase song ID. Each run should:

- Fetch all liked song IDs to detect additions.
- Avoid metadata lookup for songs already classified unless forced.
- Avoid adding a song to a genre playlist if the local state says that song was already added successfully.
- Retry only failed operations and newly discovered songs.
- Support explicit reclassification commands for one song, selected genres, or a date range.

## Playlist Safety Rules

The tool must enforce these rules in code:

- The original liked playlist is read-only.
- No operation may remove a song from any playlist in the first version.
- Classification playlists are named with a configurable prefix, defaulting to `Genre - `.
- Before writing, the tool resolves target playlist IDs and stores them locally.
- Dry-run mode shows planned playlist additions without calling write APIs.
- Write operations are idempotent at the local state level.

## Classification Rules

The first version uses `genres.yml` as an editable taxonomy file.

Each genre entry should include:

- Canonical genre name.
- Playlist name.
- Aliases and related source tags.
- Parent family such as electronic, hiphop, rock, jazz, ambient, classical, or world.
- Optional negative tags that reduce confidence.
- Optional minimum score for automatic sync.

Example genre families:

- Electronic: house, deep house, tech house, garage, breakbeat, drum and bass, ambient, downtempo, trip hop, IDM, trance, techno.
- Hip-hop and R&B: jazz hiphop, boom bap, trap, lo-fi hiphop, neo soul, alternative R&B.
- Rock and instrumental: post-rock, math rock, shoegaze, dream pop, indie rock, progressive rock, psychedelic rock.
- Jazz and fusion: nu jazz, acid jazz, jazz fusion, modal jazz, bebop, soul jazz.
- Ambient, new age, and crossover: new age, modern classical, minimalism, neoclassical, soundtrack, world fusion.

Scoring should start simple and explainable:

- Strong source tag match adds more confidence.
- Multiple independent source matches increase confidence.
- Artist-level tags count less than track-level or album-level tags.
- Generic tags such as `pop`, `rock`, or `electronic` count less than specific tags.
- Conflicting tags lower confidence and may trigger review.

## Review Behavior

The review queue can begin as a local command-line table or local HTML page. It should show:

- Song title, artists, album.
- Candidate genres and confidence scores.
- Source tags and source names.
- Suggested playlist additions.

The user can:

- Confirm all suggested genres.
- Remove a suggested genre.
- Add another genre from the taxonomy.
- Mark the song as ignored.
- Request reclassification after editing taxonomy rules.

## Scheduling

The first version should support manual runs. Daily scheduling can be added through a local scheduler after manual behavior is stable. The scheduled run should use the same incremental pipeline and default to safe write behavior configured by the user.

## Configuration

Suggested local files:

- `config.yml`: user settings, thresholds, playlist prefix, source API keys, dry-run default.
- `genres.yml`: editable genre taxonomy.
- `music_classify.db`: SQLite state database.
- `.env`: optional local secrets, ignored by git.

## Error Handling

- If NetEase login expires, pause and ask the user to log in again.
- If a metadata source fails, record the failure and continue with other sources.
- If classification has insufficient evidence, send the song to review.
- If playlist creation or song insertion fails, record the failed operation for retry.
- Never retry a write blindly if the local state says it already succeeded.

## Testing Strategy

The implementation should include focused tests for:

- Incremental song detection.
- Genre alias mapping and scoring.
- Multi-genre classification.
- Low-confidence review routing.
- Playlist write idempotency.
- Liked playlist read-only safety checks.

Integration tests can use mocked NetEase and metadata adapters first. Live API tests should be opt-in because they depend on the user's account and network state.

## First Implementation Slice

The smallest useful version should:

1. Initialize config, taxonomy, and SQLite state.
2. Authenticate to NetEase and fetch liked song IDs.
3. Insert only new songs into SQLite.
4. Classify new songs from mocked or cached metadata.
5. Produce a dry-run report showing planned playlist additions and review items.

After that works, enable real metadata lookup and guarded playlist writes.
