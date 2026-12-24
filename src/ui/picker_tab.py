"""Color picker tab: pick a color and see the tracks with the closest covers."""

import streamlit as st

from src.colors.conversion import hex_to_rgb
from src.colors.picker import closest_tracks
from src.ui.components import cover_grid, save_form


def render(result, exporter) -> None:
    """Show the color picker, the tolerance slider, results and saving."""
    color = st.color_picker("Pick a color", value="#1db954")
    tolerance = st.slider("Tolerance", min_value=0, max_value=100, value=20)

    matches = closest_tracks(
        result.tracks, result.palettes, hex_to_rgb(color), tolerance
    )
    st.caption(f"{len(matches)} track(s) within tolerance.")
    if matches:
        save_form(result, exporter, color, matches)
        cover_grid(matches)
