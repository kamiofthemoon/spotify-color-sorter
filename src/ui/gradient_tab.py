"""Gradient tab: order covers into a smooth color transition, then save."""

import streamlit as st

from src.sorting.gradient import order, smoothness
from src.spotify.models import LIKED_SONGS_ID
from src.ui.components import cover_strip, save_form

METHODS = ["Hue", "Step", "Nearest neighbor"]


def _reorder_original(result, exporter, ordered) -> None:
    """Reorder the original playlist in place, with confirm and undo."""
    sure = st.checkbox("I want to change the order of the original playlist")
    try:
        if st.button("Reorder original playlist", disabled=not sure):
            exporter.reorder_original(result.source, ordered)
            st.success("Reordered the original playlist.")
        if exporter.can_undo(result.source) and st.button("Undo reorder"):
            exporter.undo_reorder(result.source)
            st.success("Restored the original order.")
    except ValueError as err:  # e.g. the playlist changed in the meantime
        st.error(str(err))


def render(result, exporter, can_modify: bool) -> None:
    """Show the method, the score, the save options and the ordered covers."""
    method = st.radio("Method", METHODS, horizontal=True)
    ordered = order(result.tracks, result.palettes, method)
    score = smoothness(ordered, result.palettes)
    st.caption(f"Smoothness: {score:.1f} (lower is smoother)")

    mode = "New playlist"
    if can_modify and result.source.id != LIKED_SONGS_ID:
        mode = st.radio("Save as", ["New playlist", "Reorder original"])

    if mode == "New playlist":
        save_form(result, exporter, "gradient", ordered)
    else:
        _reorder_original(result, exporter, ordered)

    cover_strip(ordered)
