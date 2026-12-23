"""Color picker tab: pick a color and see the tracks with the closest covers."""

import streamlit as st

from src.colors.picker import closest_tracks
from src.ui.components import cover_grid


def _hex_to_rgb(value: str) -> tuple[int, int, int]:
    """Turn a '#rrggbb' string into an (r, g, b) tuple."""
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def render(result, exporter) -> None:  # pylint: disable=unused-argument
    """Show the color picker, the tolerance slider and live results."""
    if result is None:
        st.info("Run the analysis first.")
        return

    color = st.color_picker("Pick a color", value="#1DB954")
    tolerance = st.slider("Tolerance", min_value=0, max_value=100, value=20)

    matches = closest_tracks(
        result.tracks, result.palettes, _hex_to_rgb(color), tolerance
    )
    st.caption(f"{len(matches)} track(s) within tolerance.")
    cover_grid(matches, key_prefix="picker")
