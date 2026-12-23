"""Shared Streamlit widgets used by several views."""

import streamlit as st

from src.spotify.models import Track


def _show_cover(track: Track, key: str) -> bool:
    """Draw one cover with its label and return True if it was clicked."""
    st.image(track.image_url, width="stretch")
    st.caption(f"{track.name} — {', '.join(track.artists)}")
    # the key must be unique, or Streamlit raises on duplicate buttons
    return st.button("Open", key=key)


def cover_grid(
    tracks: list[Track], columns: int = 5, key_prefix: str = ""
) -> Track | None:
    """Show covers in a grid and return the track whose cover was clicked.

    ``key_prefix`` keeps button keys unique between grids (for example in
    different tabs); the position does it for a track that appears twice.
    """
    clicked = None
    for start in range(0, len(tracks), columns):
        row_tracks = tracks[start : start + columns]
        cells = st.columns(columns)
        for position, (cell, track) in enumerate(zip(cells, row_tracks), start):
            with cell:
                if _show_cover(track, key=f"cover_{key_prefix}_{position}_{track.id}"):
                    clicked = track
    return clicked


def cover_strip(tracks: list[Track]) -> None:
    """Show covers in a single horizontal row, as a gradient preview."""
    cells = st.columns(len(tracks)) if tracks else []
    for cell, track in zip(cells, tracks):
        cell.image(track.image_url, width="stretch")


def save_form(default_name: str) -> tuple[str, bool]:
    """Show an editable name and a save button; return (name, confirmed)."""
    name = st.text_input("Playlist name", value=default_name)
    confirmed = st.button("Save", disabled=not name.strip())
    return name.strip(), confirmed
