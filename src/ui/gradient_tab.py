"""Gradient tab: order covers into a smooth color transition, then save."""

import streamlit as st

from src.sorting.gradient import order, smoothness
from src.spotify.models import LIKED_SONGS_ID
from src.ui.components import cover_strip, save_form

METHODS = ["Hue", "Step", "Nearest neighbor"]


def _order_and_score(result, method):
    """Return the ordered tracks and their smoothness score."""
    ordered = order(result.tracks, result.palettes, method)
    return ordered, smoothness(ordered, result.palettes)


def _save_as_new(result, exporter, ordered) -> None:
    """Save the gradient as a brand new playlist."""
    name, confirmed = save_form(f"{result.source.name} · gradient")
    if not confirmed:
        return
    exporter.save_as_new(result.source, "gradient", ordered, name)
    st.success(f"Saved “{name}”.")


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


def render(result, exporter, can_modify) -> None:
    """Show the method, a preview strip, the score, and the save options."""
    if result is None:
        st.info("Run the analysis first.")
        return

    method = st.radio("Method", METHODS, horizontal=True)
    ordered, score = _order_and_score(result, method)

    st.caption(f"Smoothness: {score:.1f} (lower is smoother)")
    cover_strip(ordered)

    # Reordering changes the source playlist, so it needs Liked Songs to be
    # excluded and the user to own (or collaborate on) the playlist.
    can_reorder = can_modify and result.source.id != LIKED_SONGS_ID
    if not can_reorder:
        _save_as_new(result, exporter, ordered)
        return

    mode = st.radio("Save as", ["New playlist", "Reorder original"])
    if mode == "New playlist":
        _save_as_new(result, exporter, ordered)
    else:
        _reorder_original(result, exporter, ordered)
