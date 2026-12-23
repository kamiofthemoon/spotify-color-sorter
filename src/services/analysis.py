"""Analysis service: tracks, palettes (cached), presets and chart points for the UI."""

from __future__ import annotations

import io
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass

import requests
from PIL import Image

from src.colors.conversion import rgb_to_hsv
from src.colors.extraction import Palette, PaletteColor, extract_palette
from src.colors.presets import PRESETS, classify_palette
from src.spotify.models import Playlist, Track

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
