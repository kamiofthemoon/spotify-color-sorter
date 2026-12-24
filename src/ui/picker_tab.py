"""Color picker tab: pick a color and see the tracks with the closest covers."""

import streamlit as st

from src.colors.conversion import hex_to_rgb
from src.colors.picker import closest_tracks
from src.ui.components import cover_grid


def render(result, exporter, can_modify) -> None:  # pylint: disable=unused-argument
    """Show the color picker, the tolerance slider and live results."""
    if result is None:
        st.info("Run the analysis first.")
        return

    color = st.color_picker("Pick a color", value="#1DB954")
    tolerance = st.slider("Tolerance", min_value=0, max_value=100, value=20)

    matches = closest_tracks(
        result.tracks, result.palettes, hex_to_rgb(color), tolerance
    )
    st.caption(f"{len(matches)} track(s) within tolerance.")
    cover_grid(matches)
