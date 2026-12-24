"""Color picker tab: pick a color and see the tracks with the closest covers."""

import streamlit as st

from src.colors.conversion import hex_to_rgb
from src.colors.picker import closest_tracks
from src.ui.components import cover_grid, save_form


def render(result, exporter, can_modify) -> None:  # pylint: disable=unused-argument
    """Show the color picker, the tolerance slider, results and saving."""
    color = st.color_picker("Pick a color", value="#1db954")
    tolerance = st.slider("Tolerance", min_value=0, max_value=100, value=20)

    matches = closest_tracks(
        result.tracks, result.palettes, hex_to_rgb(color), tolerance
    )
    st.caption(f"{len(matches)} track(s) within tolerance.")
    if not matches:
        return

    name, confirmed = save_form(f"{result.source.name} · {color}")
    if confirmed:
        exporter.save_as_new(result.source, color, matches, name)
        st.success(f"Saved “{name}”.")
    cover_grid(matches)
