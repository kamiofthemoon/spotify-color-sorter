"""Analysis service: tracks, palettes (cached), presets and chart points for the UI."""

from __future__ import annotations

from dataclasses import dataclass

from src.colors.conversion import rgb_to_hsv
from src.colors.extraction import Palette, PaletteColor
from src.colors.presets import PRESETS, classify_palette
from src.spotify.models import Playlist, Track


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
