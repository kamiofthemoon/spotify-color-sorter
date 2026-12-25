# Spotify Color Sorter

**Repository:** https://github.com/kamiofthemoon/spotify-color-sorter

A web application that organizes a Spotify library by the colors of its album covers. It reads the user's playlists and Liked Songs, extracts a color palette from every cover and lets the user:

- see the colors of a playlist in two charts (tracks per color, color wheel);
- split a playlist into one playlist per color (11 presets: Red, Orange, Yellow, Green, Blue, Purple, Pink, Brown, Black, White, Gray);
- find the tracks whose covers are close to a chosen color, picked freely or taken from a cover;
- order a playlist so that the covers form a smooth color gradient, saved as a new playlist or by reordering the original one, with undo.

![Library](docs/screenshots/02-library.jpg)

## Team

| Member | GitHub |
|---|---|
| Ioana-Ruxandra Banu | [kamiofthemoon](https://github.com/kamiofthemoon) |
| Ilinca Savu | [ilincasavu](https://github.com/ilincasavu) |
| Delia-Andrada Mușat | [mDeliaa](https://github.com/mDeliaa) |

## Languages and technologies

- **Python 3.11+**
- **Streamlit** for the web interface, **Plotly** for the charts
- **Spotify Web API** through **spotipy** (login with Authorization Code + PKCE), **requests** for downloading covers
- **Pillow**, **NumPy**, **scikit-learn** (k-means), **scikit-image** (CIELAB, ΔE 2000) and **colorthief** (median cut) for the color analysis
- **SQLite** (`sqlite3`) for the local cache of palettes, generated playlists and undo history
- **pytest** for tests, **black** and **pylint** for code style, **pre-commit** and **GitHub Actions** for automatic checks

The architecture and the design decisions are described in [design.md](design.md).

## Running the application

### 1. Spotify access

The Spotify app is in Development Mode, so only accounts added to its allowlist can log in. To try the application with your own Spotify account, send us the e-mail address of that account and we will add it. Without an account on the allowlist, you can still try the interface with fake data (step 4).

### 2. Installation

```bash
git clone https://github.com/kamiofthemoon/spotify-color-sorter.git
cd spotify-color-sorter
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configuration

Copy `.env.example` to `.env` and fill in the Client ID we send you:

```
SPOTIFY_CLIENT_ID=<client id>
SPOTIFY_REDIRECT_URI=http://127.0.0.1:8888/callback
```

### 4. Start

From the project root:

```bash
python -m streamlit run src/main.py
```

The interface opens at http://localhost:8501. The first time, a browser tab asks you to log in to Spotify and to accept the permissions; after that, the login is remembered until you press **Log out**.

To try the interface without a Spotify account, with fake playlists:

```bash
python -m streamlit run scripts/ui_demo.py
```

### 5. Using the application

1. **Your library** shows Liked Songs and all playlists. **Open** analyzes a playlist (the first time, every cover is downloaded and analyzed; later, palettes come from the local cache).
2. **Overview** shows how many tracks fall into each color and a color wheel of the covers.
3. **Presets**: check one or more colors and press **Create playlists** to get one playlist per color.
4. **Color picker**: pick a color, or take one from a cover with **Pick a cover to use its colors**, then set the tolerance and press **Save**.
5. **Gradient**: choose a method (Hue, Step or Nearest neighbor) and save the result as a **New playlist**, or **Reorder original** (only for playlists you own). **Undo reorder** restores the previous order.
6. **Log out** deletes the login token and all local data.

### Tests and checks

```bash
pytest                  # unit tests, no internet or Spotify account needed
pylint src tests scripts
black --check .
```

The evaluation of the color extraction methods (needs a Spotify login) runs with:

```bash
python -m scripts.evaluate
```

## Screenshots

**Spotify login and permissions**

![Spotify login and permissions](docs/screenshots/01-login.jpg)

**Library**

![Library](docs/screenshots/02-library.jpg)

**Overview: tracks per color and color wheel**

![Overview: tracks per color and color wheel](docs/screenshots/03-overview.jpg)

**Presets**

![Presets](docs/screenshots/04-presets.jpg)

**Color picker with a chosen color**

![Color picker with a chosen color](docs/screenshots/05-color-picker-custom.jpg)

**Choosing a cover**

![Choosing a cover](docs/screenshots/06-color-picker-covers.jpg)

**Colors taken from a cover**

![Colors taken from a cover](docs/screenshots/07-color-picker-palette.jpg)

**Gradient order**

![Gradient order](docs/screenshots/08-gradient.jpg)

**The gradient saved as a new playlist, in Spotify**

![The gradient saved as a new playlist, in Spotify](docs/screenshots/09-gradient-new-playlist.jpg)

**The original playlist reordered, in Spotify (the "Date added" column is kept)**

![The original playlist reordered, in Spotify (the "Date added" column is kept)](docs/screenshots/10-gradient-reordered-original.jpg)

**Undo restores the original order in Spotify**

![Undo restores the original order in Spotify](docs/screenshots/11-undo-reorder.jpg)

**Log out**

![Log out](docs/screenshots/12-logout.jpg)

## Individual contributions

**Ioana-Ruxandra Banu**
- Spotify integration (`src/spotify/`): PKCE login, data classes and API response parsing, the API client (pagination, playlist creation, batch writes, reordering).
- Local storage (`src/storage/`): SQLite schema, palette cache, history of generated playlists and of original orders, deleting local data on log out.
- Minimal reorder plan (`src/sorting/reorder.py`) and the export service (`src/services/export.py`): saving as a new playlist, reordering the original playlist, undo; log out (`src/services/session.py`).
- Project setup: repository, branch protection and code owners, pre-commit hooks, black and pylint configuration, the GitHub Actions lint workflow, the PR template.
- Owner of the Spotify app (Development Mode, allowlist); `scripts/smoke_test.py` and `scripts/dump_samples.py`.
- The manually labeled covers (`data/labels.csv`), the screenshots and the README.

**Ilinca Savu**
- Color analysis (`src/colors/`): HEX/RGB/CIELAB/HSV conversions, ΔE 2000 distances, palette extraction with k-means and the accent color, the median cut variant (colorthief), the 11 presets and the color picker.
- Gradient orders (`src/sorting/gradient.py`): Hue, Step and Nearest neighbor with 2-opt, and the smoothness score.
- The analysis service (`src/services/analysis.py`): parallel cover downloads, palette cache, preset groups and chart points.
- The evaluation of the extraction methods (`scripts/evaluate.py`): k-means vs. median cut, with and without saturation weighting.

**Delia-Andrada Mușat**
- The Streamlit interface (`src/main.py`, `src/ui/`): navigation, the library, the playlist view with its four tabs (Overview, Presets, Color picker, Gradient), shared components, charts, the dark theme, error messages and log out.
- Interface tests with Streamlit's `AppTest` and the fakes they use (`tests/fakes.py`).
- `scripts/ui_demo.py`, which runs the interface with a fake account.

Each member wrote the tests and the `design.md` sections for their own modules and reviewed the others' pull requests.

## Difficulties and solutions

- **Spotify API changes in 2026.** In Development Mode, playlist endpoints moved from `/tracks` to `/items`, playlist items keep the track under `item` instead of `track`, and spotipy still called a removed endpoint for creating playlists. We parse both response shapes and create playlists with `POST /me/playlists` directly. Spotify also no longer accepts `localhost` as a redirect URI, so the login uses `http://127.0.0.1:8888/callback`.
- **Reordering without losing the "Date added" dates.** Replacing the tracks of a playlist resets every track's "Date added". We reorder with single moves instead and keep their number minimal: the tracks on a longest increasing subsequence stay in place and only the others are moved (O(n log n)). Each move passes the playlist's latest `snapshot_id`, and the original order is saved before the first move, so undo works even if a reorder stops half-way.
- **Slow analysis of large playlists.** Downloading and analyzing hundreds of covers took too long. Covers are downloaded in parallel, each album is analyzed only once, and palettes are cached in SQLite together with the cover URL and the extraction method, so a changed cover or algorithm is analyzed again.
- **Reds split at both ends of the gradient.** Hue is a circle, so sorting by hue alone put reds at both ends. The order now starts after the largest gap in the hue circle. Nearest neighbor ordering used ΔE at first, which was too slow for large playlists, so it uses the Euclidean distance in CIELAB, improved with 2-opt.
- **Rate limits.** Every reorder move is one API request, so repeated reorders of large playlists hit Spotify's rate limit, which is shared by everyone using the same app. The app shows a message for HTTP 429; for long waits we documented that the app must be stopped and restarted later.
- **A reference set for the evaluation.** Comparing extraction methods needed covers with known colors. We labeled 100 covers by hand in `data/labels.csv`, following the same rules as the preset classification (dominant color first, every color covering about a quarter of the cover, the accent last), so the results can be compared directly.
- **Streamlit reruns.** Streamlit runs the whole script after every click, which reconnected to Spotify and analyzed the playlist again. The client and the database connection are cached with `st.cache_resource`, and the analysis result is kept in the session state.
- **Working in a team with git.** With "Rebase and merge", our personal branches diverged from `main` after every merged pull request. We settled on `git fetch`, `git rebase origin/main` and `git push --force-with-lease`, and documented it in a shared guide.
