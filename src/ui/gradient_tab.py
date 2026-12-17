"""Gradient tab: order covers into a smooth color transition, then save."""

import streamlit as st

from src.ui.components import cover_strip, save_form
from src.ui.optional import load

METHODS = ["Hue", "Step", "Nearest neighbor"]


def _order_and_score(result, method):
    """Return (ordered_tracks, smoothness) or None if the service is missing."""
    order = load("src.sorting.gradient", "order")
    smoothness = load("src.sorting.gradient", "smoothness")
    if order is None or smoothness is None:
        st.info("Gradient service not implemented yet.")
        return None
    ordered = order(result.tracks, result.palettes, method)
    return ordered, smoothness(ordered, result.palettes)


def _save_as_new(result, ordered) -> None:
    """Save the gradient as a brand new playlist."""
    name, confirmed = save_form(f"{result.source.name} · gradient")
    if not confirmed:
        return
    save_as_new = load("src.services.export", "save_as_new")
    if save_as_new is None:
        st.info("Export service not implemented yet.")
        return
    save_as_new(result.source, "gradient", ordered, name)
    st.success("Saved as a new playlist.")


def _reorder_original(result, ordered) -> None:
    """Reorder the original playlist in place, with confirm and undo."""
    reorder = load("src.services.export", "reorder_original")
    undo = load("src.services.export", "undo_reorder")
    if reorder is None:
        st.info("Export service not implemented yet.")
        return
    if st.button("Reorder original playlist"):
        reorder(result.source, ordered)
        st.success("Reordered the original playlist.")
    if undo is not None and st.button("Undo reorder"):
        undo(result.source)
        st.success("Restored the original order.")


def render(result) -> None:
    """Show the method, a preview strip, the score, and the save options."""
    if result is None:
        st.info("Run the analysis first.")
        return

    method = st.radio("Method", METHODS, horizontal=True)
    scored = _order_and_score(result, method)
    if scored is None:
        return
    ordered, score = scored

    st.caption(f"Smoothness: {score:.1f} (lower is smoother)")
    cover_strip(ordered)

    # Liked Songs cannot be reordered through the API, so offer only a new playlist.
    if result.source.id == "liked":
        _save_as_new(result, ordered)
        return

    mode = st.radio("Save as", ["New playlist", "Reorder original"])
    if mode == "New playlist":
        _save_as_new(result, ordered)
    else:
        _reorder_original(result, ordered)
