"""Analysis service: tracks, palettes (cached), presets and chart points for the UI."""

from __future__ import annotations

import io
import sqlite3
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from typing import TYPE_CHECKING

import requests
from PIL import Image

from src.colors.conversion import rgb_to_hsv
from src.colors.presets import PRESETS, classify_palette
from src.colors.extraction import METHOD, Palette, PaletteColor, extract_palette
from src.spotify.models import LIKED_SONGS_ID, Playlist, Track
from src.storage.palette_cache import get_palettes, save_palettes

# SpotifyClient is only needed for type hints; tests pass a fake client.
if TYPE_CHECKING:
    from src.spotify.client import SpotifyClient

DOWNLOAD_TIMEOUT = 10  # seconds to wait for one cover
MAX_WORKERS = 8  # covers downloaded at the same time


@dataclass(frozen=True)
class AnalysisResult:
    """Everything the playlist tabs need, computed once per playlist."""

    source: Playlist
    tracks: list[Track]
    palettes: dict[str, Palette]  # by album_id
    preset_counts: dict[str, int]
    preset_tracks: dict[str, list[Track]]
    palette_points: list[tuple[float, float]]  # (hue, saturation) per track


def _key_color(palette: Palette) -> PaletteColor:
    """Color that represents a cover: the accent if there is one, else the dominant."""
    if palette.accent is not None:
        return palette.accent
    return palette.dominant


def _group_by_preset(
    tracks: list[Track], palettes: dict[str, Palette]
) -> tuple[dict[str, int], dict[str, list[Track]]]:
    """Tracks and track counts per preset; a track can belong to several presets."""
    # every preset is present, in the order of PRESETS, even with no tracks
    preset_tracks = {}
    for name in PRESETS:
        preset_tracks[name] = []

    for track in tracks:
        palette = palettes.get(track.album_id)

        # covers whose analysis failed have no palette and no preset
        if palette is None:
            continue

        for name in classify_palette(palette):
            preset_tracks[name].append(track)

    preset_counts = {}

    for name, track_list in preset_tracks.items():
        preset_counts[name] = len(track_list)

    return preset_counts, preset_tracks


def _palette_points(
    tracks: list[Track], palettes: dict[str, Palette]
) -> list[tuple[float, float]]:
    """(hue, saturation) of each track's cover, for the color wheel chart."""
    # one point per track, not per album: the chart shows how much of the playlist
    # has each color
    points = []
    for track in tracks:
        palette = palettes.get(track.album_id)

        if palette is None:
            continue

        color = _key_color(palette)
        hue, saturation, _ = rgb_to_hsv(color.rgb)
        points.append((hue, saturation))

    return points


def download_image(url: str) -> Image.Image:
    """Download a cover from Spotify's image CDN; it is never saved to disk."""
    # send the request to the server
    response = requests.get(url, timeout=DOWNLOAD_TIMEOUT)
    # an error status (404, 500...) raises instead of reading an error page
    response.raise_for_status()
    return Image.open(io.BytesIO(response.content))


def _analyze_cover(url: str) -> Palette | None:
    """Palette of one cover, or None if it cannot be downloaded or read."""
    try:
        image = download_image(url)
        # the image is decoded here, so a broken file fails inside the try
        return extract_palette(image)
    except (requests.RequestException, OSError):
        # OSError also covers corrupted or truncated images that Pillow cannot read
        return None


def _analyze_covers(
    tracks: list[Track], on_progress: Callable[[int, int], None] | None = None
) -> dict[str, Palette]:
    """Palettes of the tracks' albums, analyzed in parallel; failed ones left out."""
    # one download per album: tracks of the same album share a cover
    covers = {}

    for track in tracks:
        covers[track.album_id] = track.image_url

    palettes = {}
    total = len(covers)

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        # each future is a palette still being computed in another thread
        futures = {}
        for album_id, url in covers.items():
            future = executor.submit(_analyze_cover, url)  # start execution
            futures[future] = album_id

        # results arrive in the order they finish; this loop runs in the caller's
        # thread, so on_progress can safely update Streamlit
        done = 0  # number of albums for which analysis has finished
        for future in as_completed(futures):
            done += 1
            palette = future.result()
            if palette is not None:
                palettes[futures[future]] = palette
            if on_progress is not None:
                on_progress(done, total)

    return palettes


def load_tracks(client: SpotifyClient, playlist: Playlist) -> list[Track]:
    """Tracks of Liked Songs or of a playlist."""
    # Liked Songs is not a real playlist in the API, so it has its own call
    if playlist.id == LIKED_SONGS_ID:
        return client.liked_tracks()
    return client.playlist_tracks(playlist.id)


def analyze(
    client: SpotifyClient,
    playlist: Playlist,
    conn: sqlite3.Connection,
    on_progress: Callable[[int, int], None] | None = None,
) -> AnalysisResult:
    """Tracks, palettes (from the cache or analyzed now), presets and chart points."""
    tracks = load_tracks(client, playlist)

    # palettes already known: same cover URL and same extraction method
    palettes = get_palettes(conn, tracks, METHOD)

    # only the tracks whose album is not in the cache need their cover analyzed
    missing = []
    for track in tracks:
        if track.album_id not in palettes:
            missing.append(track)

    new_palettes = _analyze_covers(missing, on_progress)

    # saved here, in the main thread, after all analysis threads have finished;
    # failed covers are not saved, so they are tried again next time
    if new_palettes:
        save_palettes(conn, missing, new_palettes, METHOD)

    palettes.update(new_palettes)

    preset_counts, preset_tracks = _group_by_preset(tracks, palettes)
    palette_points = _palette_points(tracks, palettes)

    return AnalysisResult(
        source=playlist,
        tracks=tracks,
        palettes=palettes,
        preset_counts=preset_counts,
        preset_tracks=preset_tracks,
        palette_points=palette_points,
    )
