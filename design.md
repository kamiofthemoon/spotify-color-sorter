# Spotify Color Sorter – Design

## 1. Overview

Spotify Color Sorter is a Streamlit web app that organizes a Spotify library by the colors of album covers. The code is split into layers, and each layer only calls the ones below it:

```
ui/, main.py         Streamlit interface
services/            application logic used by the UI
spotify/  storage/  colors/  sorting/
```

## 2. Components

### 2.1 Spotify (`src/spotify/`)

The only package that talks to the Spotify Web API. The rest of the app works with `Track` and `Playlist` objects and never with raw JSON.

#### Login (`auth.py`)

`create_spotify()` logs in with Authorization Code + PKCE, so no client secret is needed. It reads `SPOTIFY_CLIENT_ID` and `SPOTIFY_REDIRECT_URI` from `.env` and raises `RuntimeError` if one is missing. The token is saved in `.cache` and refreshed automatically.

Requested scopes:

| Scope | Needed for |
| --- | --- |
| `user-library-read` | reading Liked Songs |
| `playlist-read-private`, `playlist-read-collaborative` | reading the user's playlists |
| `playlist-modify-private` | creating and updating generated playlists |
| `playlist-modify-public` | reordering the user's public playlists |

#### Data classes (`models.py`)

Both classes are immutable (`frozen=True`).

| Class | Fields |
| --- | --- |
| `Track` | `id`, `uri`, `name`, `artists` (tuple), `album_id`, `album_name`, `image_url` |
| `Playlist` | `id`, `name`, `owner_id`, `collaborative`, `track_count`, `image_url` (may be `None`), `snapshot_id`; method `can_modify(user_id)` |

| Function | What it does |
| --- | --- |
| `pick_image_url(images)` | picks the image whose width is closest to 300 px, or `None` |
| `parse_track(entry)` | builds a `Track` from a Liked Songs or playlist item; `None` if the item is unusable |
| `parse_playlist(item)` | builds a `Playlist`; `None` for a null item |

A track is **unusable** if it is a podcast episode, a local file, unavailable, or has no cover. It never becomes a `Track`, so the rest of the app does not need to check for these cases.

#### API client (`client.py`)

`SpotifyClient()` logs in through `create_spotify()`. Tests pass a fake spotipy object instead: `SpotifyClient(fake)`.

| Method | Returns | Notes |
| --- | --- | --- |
| `user_id` (property) | `str` | asked once, then remembered |
| `liked_tracks()` | `list[Track]` | all pages, unusable items skipped |
| `playlists()` | `list[Playlist]` | all playlists in the library |
| `playlist_tracks(id)` | `list[Track]` | usable tracks, in order |
| `playlist_uris(id)` | `list[str \| None]` | every position kept (duplicates, episodes, local files); `None` for a null item |
| `create_playlist(name, description="")` | playlist id | always private |
| `add_tracks(id, uris)` | `None` | appended in batches of 100, in order |
| `replace_tracks(id, uris)` | `None` | replaces all content; only for generated playlists |
| `reorder(id, range_start, insert_before, snapshot_id)` | new `snapshot_id` | moves one item and keeps its "added at" date |

Reading uses pages of 50 items, writing uses batches of 100 URIs (Spotify's limits).

**How `reorder` counts positions.** `insert_before` is a position in the order *before* the move:

| Playlist | Call | Result |
| --- | --- | --- |
| `[A, B, C, D]` | `range_start=0, insert_before=3` | `[B, C, A, D]` |
| `[A, B, C, D]` | `range_start=0, insert_before=4` | `[B, C, D, A]` |
| `[A, B, C, D]` | `range_start=3, insert_before=0` | `[D, A, B, C]` |

Each call returns the new `snapshot_id`, which is passed to the next call.

### 2.2 Storage (`src/storage/`)

_To be completed: SQLite connection, palette cache, history of generated and reordered playlists._

### 2.3 Color analysis (`src/colors/`)

_To be completed: color conversions, ΔE distance, palette extraction, presets, color picker._

### 2.4 Sorting (`src/sorting/`)

_To be completed (`gradient.py`, `reorder.py`): gradient methods, smoothness score, minimal reorder plan._

### 2.5 Services (`src/services/`)

_To be completed (`analysis.py`, `export.py`): functions called by the UI._

### 2.6 User interface (`src/ui/`, `main.py`)

_To be completed: pages, tabs, shared components, UI flow._

## 3. Database schema

_To be completed: tables, columns and what each one is used for._

## 4. Development workflow

### Branches and pull requests

- Each member works on a branch with their name.
- `main` is protected: changes arrive only through a pull request with one approval, and only "rebase merging" is allowed, so the history stays linear.
- Before opening a pull request, the branch is updated with `git rebase main`.
- A pull request is opened when a feature is finished, not after every commit, and its description follows `.github/pull_request_template.md` (What, Why, How to test).
- `.github/CODEOWNERS` requires a review from the whole team for changes to CI, dependencies and linter configuration.

### Commits

Commit messages follow [Conventional Commits](https://www.conventionalcommits.org): `type(scope): description`, e.g. `feat(spotify): add parse_track`. Allowed types: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`, `build`, `ci`, `perf`.

### Automatic checks

| When | Check | Configured in |
| --- | --- | --- |
| every commit | trailing spaces, final newline, large files, private keys | `.pre-commit-config.yaml` |
| every commit | black (formatting), pylint (linting) | `.pre-commit-config.yaml`, `pyproject.toml` |
| every commit message | Conventional Commits format | `.pre-commit-config.yaml` |
| every pull request and push to `main` | black and pylint on the whole repo | `.github/workflows/lint.yml` |

After cloning, each member runs once:

```bash
pre-commit install
pre-commit install --hook-type commit-msg
```

### Configuration

- `.env` (not in git) holds `SPOTIFY_CLIENT_ID` and `SPOTIFY_REDIRECT_URI`; `.env.example` documents them.
- The redirect URI is `http://127.0.0.1:8888/callback`, identical in `.env` and in the Spotify Developer Dashboard.
- Git ignores secrets (`.env`, `.cache`), virtual environments, the local database (`*.db`) and raw API samples (`data/samples/`).

## 5. Decisions

**Spotify API (2026 Development Mode)**

- Liked Songs items keep the track under `track`, playlist items under `item`. `parse_track` accepts both, so the client does not need to know the difference.
- A playlist's track count is in `items.total`; the old `tracks` field is missing.
- Playlists are created with `POST /me/playlists` through spotipy's internal `_post`, because spotipy 2.26 still calls the removed `POST /users/{id}/playlists`. All other playlist methods of spotipy 2.26 already use `/playlists/{id}/items`.
- HTTP 429 (too many requests) is retried by spotipy 3 times, waiting for `Retry-After`. After that it raises `SpotifyException` with status 429; code that calls the client should catch it and show a "try again later" message.

**Reordering**

- The user's own playlists are reordered with `reorder` (one move at a time), not with `replace_tracks`, because replacing resets every track's "added at" date.
- `playlist_uris` keeps every position, including episodes, local files and duplicates, because Spotify moves items by position.

**Tooling**

- `black` and `pylint` are pinned with `==` in `requirements.txt`, so the commit hooks behave the same for everyone. Other packages are pinned at the end of the project.
- `spotipy` requires at least 2.26, the first version that uses the `/items` endpoints.
- pylint runs from the project root (`init-hook` in `pyproject.toml`), so imports like `from src.spotify.models import Track` are found everywhere.
- Test functions (`test_*`) do not need docstrings; their names describe what they check.

## 6. Evaluation results

_To be completed: k-means vs. median cut, with and without saturation weighting, on the labeled covers in `data/labels.csv`._
