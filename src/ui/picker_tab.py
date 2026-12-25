"""Color picker tab: pick a color and see the tracks with the closest covers."""

import streamlit as st

from src.colors.conversion import hex_to_rgb
from src.colors.picker import closest_tracks
from src.spotify.models import Track
from src.ui.components import cover_grid, palette_swatches, save_form


def _track_label(track: Track) -> str:
    """Text such as 'Song – Artist'."""
    return f"{track.name} – {', '.join(track.artists)}"


def _color_from_track(result) -> None:
    """Let the user take a color from the palette of a track."""
    tracks = [track for track in result.tracks if track.album_id in result.palettes]
    track = st.selectbox(
        "Take a color from a track (optional)",
        tracks,
        index=None,
        format_func=_track_label,
        placeholder="Choose a track",
    )
    if track is not None:
        clicked = palette_swatches(result.palettes[track.album_id])
        if clicked:
            st.session_state.color = clicked


def render(result, exporter) -> None:
    """Show the color picker, the tolerance slider, results and saving."""
    st.session_state.setdefault("color", "#1db954")
    _color_from_track(result)
    color = st.color_picker("Pick a color", key="color")
    tolerance = st.slider("Tolerance", min_value=0, max_value=100, value=20)

    matches = closest_tracks(
        result.tracks, result.palettes, hex_to_rgb(color), tolerance
    )
    st.caption(f"{len(matches)} track(s) within tolerance.")
    if matches:
        save_form(result, exporter, color, matches)
        cover_grid(matches)
