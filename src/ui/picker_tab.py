"""Color picker tab: pick a color and see the tracks with the closest covers."""

import streamlit as st

from src.ui.components import cover_grid
from src.ui.optional import load


def _hex_to_rgb(value: str) -> tuple[int, int, int]:
    """Turn a '#rrggbb' string into an (r, g, b) tuple."""
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def _closest_tracks(result, target_rgb, tolerance):
    """Rank tracks by palette distance, or None if the service is missing."""
    closest = load("src.colors.picker", "closest_tracks")
    if closest is None:
        st.info("Color picker service not implemented yet.")
        return None
    return closest(result.tracks, result.palettes, target_rgb, tolerance)


def render(result) -> None:
    """Show the color picker, the tolerance slider and live results."""
    if result is None:
        st.info("Run the analysis first.")
        return

    color = st.color_picker("Pick a color", value="#1DB954")
    tolerance = st.slider("Tolerance", min_value=0, max_value=100, value=20)

    matches = _closest_tracks(result, _hex_to_rgb(color), tolerance)
    if matches is None:
        return
    st.caption(f"{len(matches)} track(s) within tolerance.")
    cover_grid(matches, key_prefix="picker")
