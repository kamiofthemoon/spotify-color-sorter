"""Color picker tab: pick a color and see the tracks with the closest covers."""

import streamlit as st

from src.colors.conversion import hex_to_rgb
from src.colors.picker import closest_tracks
from src.ui.components import cover_grid, cover_picker, palette_swatches, save_form


def _color_from_cover(result) -> None:
    """Optionally take a color from a cover: open the grid, pick, then its palette."""
    album_id = st.session_state.get("picked_album")

    if st.session_state.get("choosing_cover"):
        # the grid is open: show the covers and wait for a choice
        tracks = [t for t in result.tracks if t.album_id in result.palettes]
        picked = cover_picker(tracks)
        if picked is not None:
            st.session_state.picked_album = picked
            st.session_state.choosing_cover = False
            st.rerun()
    elif album_id in result.palettes:
        # a cover is chosen: show its palette and a way to change it
        clicked = palette_swatches(result.palettes[album_id])
        if clicked:
            st.session_state.color = clicked
        if st.button("Change cover"):
            st.session_state.choosing_cover = True
            st.rerun()
    else:
        # nothing chosen yet: offer to open the grid
        if st.button("🖼 Pick a cover to use its colors"):
            st.session_state.choosing_cover = True
            st.rerun()


def render(result, exporter) -> None:
    """Show the color picker, the tolerance slider, results and saving."""
    st.session_state.setdefault("color", "#1db954")
    _color_from_cover(result)
    color = st.color_picker("Pick a color", key="color")
    tolerance = st.slider("Tolerance", min_value=0, max_value=100, value=20)

    matches = closest_tracks(
        result.tracks, result.palettes, hex_to_rgb(color), tolerance
    )
    st.caption(f"{len(matches)} track(s) within tolerance.")
    if matches:
        save_form(result, exporter, color, matches)
        cover_grid(matches)
