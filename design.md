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

`create_spotify()` logs in with Authorization Code + PKCE, so no client secret is needed. It reads `SPOTIFY_CLIENT_ID` and `SPOTIFY_REDIRECT_URI` from `.env` and raises `RuntimeError` if one is missing. The token is saved in `TOKEN_CACHE` (`.cache`) and refreshed automatically. `forget_token()` deletes it, so the next login asks again.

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

`LIKED_SONGS_ID = "liked"` is the source id of Liked Songs, which is not a playlist in the API.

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
| `snapshot_id(id)` | `str` | the playlist's current version, read right before reordering |
| `album_image_url(id)` | `str \| None` | the album's cover at 300 px, or `None` if it has none; used by the evaluation |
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

The only package that works with SQLite. The database is the file `data/cache.db` (ignored by git); its tables are described in [section 3](#3-database-schema). Every function receives the connection as its first argument, so tests pass an in-memory database: `connect(":memory:")`.

#### Connection (`database.py`)

| Function | What it does |
| --- | --- |
| `connect(path=DB_PATH)` | opens the database, creating the folder, the file and the tables if needed |
| `init_schema(conn)` | creates the tables if they do not exist; safe to call on every start |
| `clear_local_data(conn)` | empties all tables (used on log out); the tables stay in place |

The connection is opened with `check_same_thread=False`, because Streamlit runs code on several threads. Rows can be read by column name: `row["palette"]`.

#### Playlist history (`playlist_history.py`)

| Function | What it does |
| --- | --- |
| `find_generated(conn, source_id, color_key)` | id of the playlist generated earlier for this source and color, or `None` |
| `save_generated(conn, source_id, color_key, playlist_id)` | remembers it; replaces the old one if there was one |
| `save_original_order(conn, playlist_id, uris, snapshot_id)` | saves the order of a playlist before reordering it |
| `last_original_order(conn, playlist_id)` | the most recently saved order, as a `SavedOrder`, or `None` |
| `delete_order(conn, order_id)` | deletes a saved order after Undo has restored it |

`SavedOrder` is an immutable data class with `id`, `playlist_id`, `uris` (tuple, `None` for a null item) and `snapshot_id`.

Saved orders work as a **stack**: every reorder adds one, every Undo restores the latest and deletes it. After two reorders, two Undos go back step by step.

#### Palette cache (`palette_cache.py`)

Each album cover is analyzed only once; its palette is saved in the `albums` table.

| Function | What it does |
| --- | --- |
| `get_palettes(conn, tracks, method)` | cached palettes of the tracks' albums, as `dict[album_id, Palette]`; albums missing from the result need analysis |
| `save_palettes(conn, tracks, palettes, method)` | saves new palettes (`dict[album_id, Palette]`) in one transaction; replaces an album's old palette |

A cached palette is used only if both are unchanged since it was saved:

- the **cover URL**, because Spotify may change an album's cover;
- the **method**, `METHOD` from `colors/extraction.py` (e.g. `"kmeans-v1"`), because the palette depends on the extraction algorithm.

Palettes are stored as JSON: `json.dumps(palette.to_dict())`, read back with `Palette.from_dict(json.loads(...))`. Tracks of the same album share one palette.

How `services/analysis.py` uses it:

1. `get_palettes(conn, tracks, METHOD)` gives the palettes already known;
2. the missing covers are downloaded and analyzed in parallel;
3. `save_palettes(conn, tracks, new_palettes, METHOD)` saves them, from the main thread.

### 2.3 Color analysis (`src/colors/`)

Pure functions: no Streamlit, no network, no database. Distances are computed in CIELAB, where equal distances look equally different to the eye; RGB does not have this property.

#### Conversions (`conversion.py`)

| Function | What it does |
| --- | --- |
| `hex_to_rgb(value)` | `"#d43f3a"` → `(212, 63, 58)`; accepts the value with or without `#`, raises `ValueError` if it does not have 6 digits |
| `rgb_to_hex(rgb)` | `(212, 63, 58)` → `"#d43f3a"` |
| `rgb_to_lab(rgb)` | RGB (0–255) to CIELAB (L in 0–100) |
| `rgb_to_hsv(rgb)` | RGB to hue in degrees (0–360), saturation and value (0–1) |

`RGB` and `LAB` are type aliases for tuples of 3 ints and 3 floats. All functions return plain Python numbers, so results can be saved as JSON.

#### Palette data classes (`extraction.py`)

Both classes are immutable (`frozen=True`).

| Class | Fields |
| --- | --- |
| `PaletteColor` | `rgb` (3 ints, 0–255), `lab` (3 floats), `share` (part of the cover, 0–1) |
| `Palette` | `colors` (tuple of `PaletteColor`, largest share first), `accent` (may be `None`); property `dominant` (the first color) |

`to_dict()` turns a palette into plain types for `json.dumps`; `Palette.from_dict()` does the opposite and turns JSON lists back into tuples, so `Palette.from_dict(json.loads(json.dumps(p.to_dict()))) == p`.

`METHOD = "kmeans-v1"` names the extraction algorithm and its version. The palette cache stores it with each palette; when the algorithm changes, the version goes up and cached palettes are recomputed.

#### Distances (`distance.py`)

| Function | What it does |
| --- | --- |
| `delta_e(lab1, lab2)` | perceptual distance ΔE (CIEDE2000, from scikit-image); 0 for the same color, 100 between black and white |
| `palette_distance(palette, wanted_lab)` | how close a cover is to a color: for each palette color, ΔE to `wanted_lab` plus `SHARE_PENALTY × (1 − share)`; returns the smallest value |

`SHARE_PENALTY = 20` (in ΔE units) makes a cover that is mostly red closer to red than a white cover with a small red detail, even if both reds are identical. Its value may be tuned during the evaluation.

#### Palette extraction (`extraction.py`)

`extract_palette(image, k=5)` returns the `Palette` of a cover:

1. The image is converted to RGB (covers can be grayscale or have transparency) and resized to 64×64, which keeps the main colors and makes the clustering fast.
2. All pixels are converted to CIELAB at once and grouped with k-means (`random_state` fixed, so the same cover always gives the same palette). The number of clusters is at most the number of distinct colors, so a one-color cover gives a one-color palette.
3. Each cluster becomes a `PaletteColor`: the mean RGB of its pixels and the fraction of pixels in it (`share`). Colors are sorted by share, largest first.

The **accent** is the most saturated palette color that covers at least 5% of the cover and is not near-black (HSV value at least 0.2). If its saturation is below 0.25, the cover is neutral (black, white or gray) and `accent` is `None`. A black cover with a small blue logo therefore has black as its dominant color and blue as its accent.

| Constant | Value | Meaning |
| --- | --- | --- |
| `SIZE` | 64 | covers are resized to `SIZE × SIZE` |
| `SEED` | 0 | k-means seed |
| `MIN_ACCENT_SHARE` | 0.05 | smallest share an accent can have |
| `MIN_ACCENT_VALUE` | 0.2 | darker colors look black and cannot be the accent |
| `MIN_ACCENT_SATURATION` | 0.25 | below it, the cover has no accent |

The thresholds are starting values and may be tuned during the evaluation; changing them means a new `METHOD` version.

`extract_palette_colorthief(image, k=5)` is a second method, used only by the evaluation: colorthief's median cut finds the colors, and each pixel of the 64×64 cover is assigned to the closest one (squared distance in CIELAB) to get the shares. The result is a `Palette` like the k-means one, with the same accent rule, so the two methods can be compared directly. colorthief has two quirks that the function handles:

- it ignores near-white pixels (all channels above 250), so it fails on an all-white cover; such covers get a single white color instead;
- it pads small palettes with repeated, made-up colors and may return a channel value of 256; duplicates are removed and values are capped at 255.

Because of the first quirk, colorthief never finds a white background. colorthief also uses a Pillow method that will be removed in Pillow 14 (October 2027).

#### Presets (`presets.py`)

`PRESETS` holds the eleven names used by the UI: `Red`, `Orange`, `Yellow`, `Green`, `Blue`, `Purple`, `Pink`, `Brown`, `Black`, `White`, `Gray`.

`classify_color(rgb)` converts the color to HSV and applies the first rule that matches:

1. value below 0.2 → `Black` (very dark colors look black whatever their hue);
2. saturation below 0.15 → `White` if value is above 0.85, otherwise `Gray` (neutral colors have no meaningful hue);
3. orange hue (15–45°) with value below 0.6 → `Brown`;
4. red hue (below 15° or from 345°) with saturation below 0.5 and value above 0.8 → `Pink`;
5. otherwise, the hue range:

| Hue (°) | 0–15 | 15–45 | 45–70 | 70–165 | 165–255 | 255–290 | 290–345 | 345–360 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Preset | Red | Orange | Yellow | Green | Blue | Purple | Pink | Red |

`classify_palette(palette, min_share=0.25)` returns the presets of a cover, largest first:

- shares of palette colors with the same preset are added up, so two reds of 15% make a red cover;
- every preset reaching `min_share` is kept; if none does, the preset of the dominant color is used;
- the accent's preset is added at the end if it is not already there, so a black cover with a blue logo counts as both `Black` and `Blue`.

The last rule extends the SAD, which only describes the 25% threshold and the dominant color.

#### Color picker (`picker.py`)

`closest_tracks(tracks, palettes, target_rgb, tolerance)` returns the tracks whose `palette_distance` to the chosen color is at most `tolerance` (ΔE), closest first. Tracks without a palette (cover analysis failed) are skipped; tracks with the same distance keep their playlist order. `colors/` imports `Track` only for type hints, so it does not depend on `spotify/` at run time.

### 2.4 Sorting (`src/sorting/`)

Pure functions on lists: no Spotify, no database.

#### Gradient (`gradient.py`)

`order(tracks, palettes, method)` returns the same tracks in gradient order; `smoothness(ordered, palettes)` is the sum of ΔE between the colors of consecutive covers, so lower means smoother. The UI shows it to compare the methods.

Each cover is represented by its accent, or by its dominant color if it has none, so a black cover with a blue logo sits among the blue covers. Tracks are split into three groups and joined in this order:

1. **colorful covers** (with an accent), sorted by the chosen method;
2. **neutral covers** (no accent: black, white, gray), from dark to light, because their hue means nothing;
3. **tracks without a palette** (cover analysis failed), in playlist order.

| Method | Function | How it orders |
| --- | --- | --- |
| `"Hue"` | `sort_by_hue` | by hue, starting right after the largest gap in the hue circle, so reds near 0° and 360° stay together |
| `"Step"` | `step_sort` | 8 hue segments of 45°, starting at the same point; lightness goes up in even segments and down in odd ones, so neighbors across segments have similar lightness |
| `"Nearest neighbor"` | `nearest_neighbor_sort` | a path that starts at the darkest cover and always moves to the closest one left, then is shortened with 2-opt (reversing parts of the path while that makes it shorter) |

All methods take and return a list of `(track, color)` pairs, so `METHODS` maps the names shown in the UI to interchangeable functions.

Nearest neighbor measures distances with the Euclidean distance in CIELAB instead of ΔE: it needs n × n distances, and ΔE would be far too slow for large playlists, while it is accurate enough to find the closest cover. 2-opt runs at most `MAX_TWO_OPT_PASSES = 3` times; even so, ordering 2000 tracks takes about 4 seconds, so the UI should cache the result.

#### Minimal reorder plan (`reorder.py`)

Plans how to turn a playlist's current order into the gradient order with as few `reorder` calls as possible. Each move is one request to Spotify and keeps the track's "added at" date.

| Name | What it does |
| --- | --- |
| `Move` | one `reorder` call: `range_start`, `insert_before` (immutable) |
| `plan_moves(current, target)` | the fewest moves that turn `current` into `target`; raises `ValueError` if the two lists do not hold the same items |
| `apply_moves(items, moves)` | the list after the moves, applied one by one like Spotify does; used in tests |
| `longest_increasing_subsequence(seq)` | indices of a longest strictly increasing subsequence, in O(n log n) |

How `plan_moves` works, for current `[A, B, C, D, E]` and target `[B, C, A, E, D]`:

1. Each current item gets its position in the target: A→2, B→0, C→1, D→4, E→3, so `[2, 0, 1, 4, 3]`.
2. Items on a longest increasing subsequence of these positions already are in the right order relative to each other, so they stay: `0, 1, 3` (B, C, E).
3. Every other item (A, D) is moved once, in target order, right before the next item already in place, or right after the last one.

The number of moves is `n − length of the LIS`, the minimum possible without duplicates. For a shuffled playlist of 5000 tracks the plan takes about 0.3 s.

`current` comes from `client.playlist_uris()`, so it may contain duplicates and `None`. The algorithm works on positions, not URIs: the k-th copy of a URI in the current order goes to the k-th position of that URI in the target.

### 2.5 Services (`src/services/`)

The only layer the UI calls. It combines the packages below it and never imports Streamlit.

#### Session (`session.py`)

`log_out(conn)` deletes all local data (`clear_local_data`), then the login token (`forget_token`). After calling it, the UI also clears Streamlit's caches (`st.cache_resource.clear()`, `st.cache_data.clear()`), because the client and loaded data are kept in memory too.

#### Analysis (`analysis.py`)

`analyze(client, playlist, conn, on_progress=None)` returns an `AnalysisResult` with everything the playlist tabs need:

| Field | Type | Used by |
| --- | --- | --- |
| `source` | `Playlist` | all tabs |
| `tracks` | `list[Track]` | all tabs |
| `palettes` | `dict[str, Palette]`, by `album_id` | Color picker, Gradient |
| `preset_counts` | `dict[str, int]`, every preset in the order of `PRESETS` | Presets |
| `preset_tracks` | `dict[str, list[Track]]`; a track can belong to several presets | Presets |
| `palette_points` | `list[tuple[float, float]]`, (hue, saturation) of each track's cover | Overview |

How it works:

1. `load_tracks` reads Liked Songs (`playlist.id == LIKED_SONGS_ID`) or the playlist.
2. `get_palettes(conn, tracks, METHOD)` gives the palettes already in the cache.
3. The covers of the other albums are downloaded and analyzed in parallel (`MAX_WORKERS = 8` threads, `DOWNLOAD_TIMEOUT = 10` s per cover), one per album. Covers are kept in memory only and never saved.
4. `on_progress(done, total)` is called after each analyzed album, from the caller's thread, so it can update `st.progress`. Albums found in the cache are not counted.
5. The new palettes are saved with `save_palettes`, in the main thread, after all analysis threads have finished.
6. Presets come from `classify_palette`, chart points from each cover's accent (or dominant color, if it has no accent).

A cover that cannot be downloaded or read is left out: its tracks have no palette, no preset and no chart point, and the gradient puts them at the end. It is not saved in the cache, so it is tried again on the next analysis. Errors from Spotify itself (for example HTTP 429) are not caught and reach the UI as `SpotifyException`.

`download_image(url)` is public, so the evaluation script can reuse it.

#### Export (`export.py`)

`Exporter(client, conn)` writes results back to Spotify and remembers what it did in the database. The UI creates it once, with the same client and connection it already has, and calls its methods:

| Method | What it does |
| --- | --- |
| `save_as_new(source, color_key, tracks, name)` | saves the tracks as a private playlist and returns its id; a playlist generated earlier from the same source and color is updated instead of creating a duplicate |
| `reorder_original(source, ordered)` | reorders the source playlist so its tracks follow `ordered`, with the fewest moves |
| `undo_reorder(source)` | restores the order saved before the last reorder |
| `can_undo(source)` | `True` if there is a reorder to undo |

`source` is the `Playlist` the tracks come from (`id` is `LIKED_SONGS_ID` for Liked Songs); `tracks` and `ordered` are lists of `Track`. `color_key` names what was generated, e.g. `"Red"` or `"gradient"`.

How `reorder_original` works:

1. The current order is read with `playlist_uris`, every position included.
2. The target order is the given tracks, followed by the playlist's other items (episodes, local files, unavailable items) in their current order.
3. `plan_moves` computes the fewest moves; if there are none, nothing is saved or sent.
4. The current order and `snapshot_id` are saved with `save_original_order`, before the first move.
5. The moves are sent one by one with `client.reorder`, each with the `snapshot_id` returned by the previous one.

`undo_reorder` takes the last saved order, moves the playlist back to it the same way, then deletes it. Saved orders form a stack, so two Undos go back two reorders.

Invalid requests raise `ValueError` with a message the UI can show (`st.error(str(err))`):

| Case | Method |
| --- | --- |
| the source is Liked Songs, which the API cannot reorder | `reorder_original` |
| a track in `ordered` is no longer in the playlist (it changed since it was loaded) | `reorder_original` |
| there is nothing to undo | `undo_reorder` |
| tracks were added to or removed from the playlist after the reorder | `undo_reorder` |

Errors from Spotify itself (for example HTTP 429) arrive as `SpotifyException`.

### 2.6 User interface (`src/ui/`, `main.py`)

The Streamlit layer. Shows data and handles user interactions; the logic is done by `services/`, `colors/` and `sorting/`. It uses only Streamlit components and the theme from `.streamlit/config.toml`, and has no custom HTML or CSS.

#### Navigation

Streamlit runs the whole script again after every click, so the app remembers where the user is in `st.session_state`:

| Key | Value | Meaning |
| --- | --- | --- |
| `selected` | `Playlist` or `None` | the open playlist; without one, the library is shown |
| `result` | `AnalysisResult` or `None` | the analysis of the open playlist, so it runs only once |

```
login → library → Open → analysis (loading bar) → four tabs
           ↑                                          │
           └────────────── Back to library ───────────┘
```

"Back to library" clears both keys, so reopening a playlist fetches fresh data from Spotify.

#### Entry point (`main.py`)

| Function | What it does |
| --- | --- |
| `get_client()`, `get_connection()` | create the Spotify client and the database connection once (`@st.cache_resource`) |
| `connect()` | returns the client, or shows which .env variables are missing and stops |
| `show_page(client, conn)` | shows the whole library or the current playlist |
| `main()` | page setup, title, "Log out", the page and the "Content provided by Spotify" footer |

"Log out" calls `log_out(conn)`, clears `st.session_state` and `st.cache_resource`, then waits for "Log in again".

`main()` turns errors into messages:

| Error | Message |
| --- | --- |
| HTTP 401, 403, 429 | a user-friendly message from ERROR_MESSAGES with a short fix |
| other `SpotifyException` | the status and message from Spotify |
| `SpotifyOauthError`, `requests.RequestException` | "Cannot reach Spotify" |

#### Views

| File | What it shows |
| --- | --- |
| `library_view.py` | Liked Songs first, then all playlists, as cards with "Open" and "Listen" buttons |
| `playlist_view.py` | the back button, the playlist name, the loading bar and the four tabs |

Any playlist in the library can be opened. Only those the user can modify can also be reordered.

#### Tabs

Each tab is a file with a `render()` function that receives the `AnalysisResult` and, if it saves something, the `Exporter`.

| Tab | File | What the user can do |
| --- | --- | --- |
| Overview | `overview_tab.py` | a preset distribution bar chart, the color wheel (angle = hue, radius = saturation), and all covers |
| Presets | `presets_tab.py` | check one or more colors, see their covers and create one playlist per color |
| Color picker | `picker_tab.py` | pick a color, or take one from a cover, set a tolerance, then see the closest covers and save them |
| Gradient | `gradient_tab.py` | choose a method, compare the smoothness, then save a new playlist or reorder the original |

Nothing is written to Spotify until the user explicitly clicks a save or reorder button. Reordering the original playlist also requires checking a confirmation box, and "Undo reorder" restores the previous order. Liked Songs and playlists the user cannot modify can only be saved as new playlists.

The `color_key` of a saved playlist is the preset name (`"Red"`), the picked color (`"#1db954"`) or `"gradient"`.

#### Shared code

| Name | What it does |
| --- | --- |
| `components.card(image_url, title, subtitle)` | draws a card and returns it, so the caller can add buttons |
| `components.cover_grid(tracks)` | cards with a "Listen" link to each track |
| `components.cover_strip(tracks)` | small covers in order, each linking to its track |
| `components.cover_picker(tracks)` | clickable covers, one per album; returns the id of the chosen album |
| `components.palette_swatches(palette)` | the colors of a cover, each with a button; returns the HEX of the clicked one |
| `components.save_form(result, exporter, color_key, tracks)` | an editable name and a "Save" button |
| `preset_style.PRESET_STYLES` | the emoji and chart color of each preset |
| `preset_label(name, count)` | presets with at least one track; labels such as `🔴 Red · 34` |

#### Demo and tests

`scripts/ui_demo.py` runs the same pages with a fake account, so the interface can be tried without a Spotify login. The tests use Streamlit's `AppTest`, with the fake client and exporter from `tests/fakes.py`.

## 3. Database schema

| Table | Columns | Key | Used for |
| --- | --- | --- | --- |
| `albums` | `album_id`, `image_url`, `palette` (JSON), `method`, `created_at` | `album_id` | palette cache: each cover is analyzed once |
| `generated_playlists` | `source_id`, `color_key`, `spotify_playlist_id`, `created_at` | `(source_id, color_key)` | updating a generated playlist instead of creating a duplicate |
| `order_snapshots` | `id`, `playlist_id`, `uris` (JSON list), `snapshot_id`, `created_at` | `id` (auto-increment) | original orders of reordered playlists, for Undo |

- `source_id` is `"liked"` for Liked Songs, otherwise a playlist id. `color_key` names what was generated, e.g. `"preset:red"`.
- The primary key of `generated_playlists` makes the database itself refuse a second playlist for the same source and color.
- `created_at` is filled in automatically by SQLite.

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
- The limit is counted per app (Client ID), not per user, so everyone using the same app shares it. Reordering a large playlist uses one request per move, so repeated reorders and undos use up the limit quickly.
- When the limit is exceeded by a lot, Spotify can ask for a very long wait (`Retry-After` of many hours). spotipy waits for it, so the app seems frozen and the 429 message never appears; the only fix is to stop the app and try again after the wait.

**Reordering**

- The user's own playlists are reordered with `reorder` (one move at a time), not with `replace_tracks`, because replacing resets every track's "added at" date.
- `playlist_uris` keeps every position, including episodes, local files and duplicates, because Spotify moves items by position.
- The plan keeps the longest increasing subsequence in place, so the number of API calls is the minimum `n − LIS`. Sorting the playlist by moving tracks one by one in target order would cost up to `n` calls.
- The LIS uses binary search (O(n log n)); the simple O(n²) version would take seconds in Python for a few thousand tracks.
- Duplicates are matched in order of appearance. This always gives the right final order; another matching could sometimes save a move, which is not worth the extra complexity.

**Export**

- `Exporter` is a class, not the separate functions planned in the SAD: the UI creates it once with the client and the database, and its methods take only what the UI already has (the source playlist, the tracks, a name). It is also easy to test with a fake client and an in-memory database.
- A generated playlist is updated only if it is still in the user's library. "Deleting" a playlist in Spotify only removes it from the library, so updating it would write to a playlist nobody sees; a new one is created instead.
- When a generated playlist is updated, it keeps its old name: the client has no method to rename playlists yet.
- The original order is saved before the first move, so a reorder that fails half-way (for example on HTTP 429) can still be undone.
- `snapshot_id` is read right before reordering, not taken from the `Playlist` loaded earlier, which may be minutes old.
- Episodes, local files and unavailable items cannot be part of a gradient, so they are moved to the end of the playlist, in their current order.

**Interface**

- Cards have a fixed width and wrap onto as many rows as needed. With `st.columns`, covers grew on wide screens and the text looked too small next to them.
- The loading bar is drawn in a slot (`st.empty`) that exists on every run. Without it, the elements below would change position after the analysis and the first click would send the user back to the first tab.
- The bar is removed only after the tabs are drawn. Until then, Streamlit may still show parts of the previous page.
- After "Log out" the app waits for a click. Showing the library right away would start a new login.

**Local data and log out**

- Log out empties the tables instead of deleting `cache.db`: the app keeps one connection open, and an open file cannot be deleted on Windows. `VACUUM` then rewrites the file, so deleted rows do not stay on disk. The Spotify developer policy asks apps to delete user data after the user disconnects.
- `log_out` deletes the data before the token: if deleting the data fails, the user stays logged in and can try again, instead of being logged out with the data still on disk.
- `log_out` only removes what is on this computer. It does not revoke the app's access in the user's Spotify account (that is done in the account settings, under "Manage apps"), and the browser may still be logged in to Spotify.
- The token path is one constant, `TOKEN_CACHE`, used both by `create_spotify()` and `forget_token()`, so log out always deletes the right file.

**Palette cache**

- Palettes are saved with one `commit` for all albums (`save_palettes`), not one per album: every commit writes to disk, which is slow, especially on a Windows drive used from WSL.
- `get_palettes` reads all cached palettes for the current method in one query and filters them in Python. One query per album would be much slower, and the table holds at most a few thousand rows.
- Changing `METHOD` invalidates the whole cache without deleting anything: old rows are ignored, then replaced when the covers are analyzed again.
- Only the main thread writes to the database. The parallel workers in `analysis.py` only download and analyze covers, so a single SQLite connection is enough.

**Tooling**

- `black` and `pylint` are pinned with `==` in `requirements.txt`, so the commit hooks behave the same for everyone. Other packages are pinned at the end of the project.
- `spotipy` requires at least 2.26, the first version that uses the `/items` endpoints.
- pylint runs from the project root (`init-hook` in `pyproject.toml`), so imports like `from src.spotify.models import Track` are found everywhere.
- Test functions (`test_*`) do not need docstrings; their names describe what they check.

## 6. Evaluation results

The palette extraction and the color presets were evaluated on 100 album covers labeled by hand in `data/labels.csv` (one to three presets per cover). The labels are used only for evaluation and never by the application. The evaluation is run with `python -m scripts.evaluate`.

**Label format.** `labels.csv` has the columns `album_id`, `album_name`, `artist`, `spotify_url` and `expected_colors`. `expected_colors` holds preset names (`Red`, `Orange`, `Yellow`, `Green`, `Blue`, `Purple`, `Pink`, `Brown`, `Black`, `White`, `Gray`) joined by `;` with no spaces, e.g. `Black;Blue`. The labels follow the same rules as `classify_palette`:

- every color that covers about a quarter of the cover or more is included;
- if no color reaches a quarter, only the dominant color is included;
- a clear colored detail on a neutral background is added as an accent;
- the dominant color comes first, the others follow from the largest area to the smallest, and the accent comes last.

Four variants were compared: k-means and median cut extraction, each classified with and without saturation weighting. Two scores are reported for each variant. Accuracy is the share of covers whose predicted presets match the labels exactly. Overlap is the mean Jaccard index between predicted and labeled presets, which also gives credit for partly correct predictions.

| Variant | Accuracy | Overlap |
|---|---|---|
| k-means | 17.0% | 46.5% |
| k-means + saturation weighting | 21.0% | 48.0% |
| median cut | 20.0% | 44.9% |
| median cut + saturation weighting | 20.0% | 43.3% |

Exact accuracy is low because most covers have two or three labeled presets, so one missing or extra preset makes the whole cover count as wrong. Overlap is the more informative score.

K-means with saturation weighting scores best on both measures, but the differences between variants are only a few covers out of 100 and are not conclusive. Weighting helps k-means mostly by reducing the cases where Black is predicted but not labeled (12 to 8).

The most frequent mistakes come from the preset thresholds rather than from the extraction: Black is often predicted in addition to the labeled colors, dark grays are classified as Black, light browns as Orange, and, with median cut, whites as Gray. Red and Orange have only 5 labeled covers each, so their results are not reliable.

Decision: the application keeps k-means extraction and classifies without weighting. The gain from weighting is too small to be conclusive on 100 covers, so it stays available as an option of `classify_palette` (`weight_by_saturation=True`). Weighting is applied at classification time, so the cached palettes are not affected and the extraction version (`METHOD`) did not change. Possible next steps are tuning the Black, Brown and White thresholds and labeling more covers, especially for the less frequent presets.
