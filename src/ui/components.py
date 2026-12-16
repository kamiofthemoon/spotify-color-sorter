"""Shared Streamlit widgets used by several views."""

import streamlit as st

from src.spotify.models import Track


def _show_cover(track: Track) -> bool:
    """Draw one cover with its label and return True if it was clicked."""
    st.image(track.image_url, use_container_width=True)
    st.caption(f"{track.name} — {', '.join(track.artists)}")
    # the key must be unique, or Streamlit raises on duplicate buttons
    return st.button("Open", key=f"cover_{track.id}")


def cover_grid(tracks: list[Track], columns: int = 5) -> Track | None:
    """Show covers in a grid and return the track whose cover was clicked."""
    clicked = None
    for start in range(0, len(tracks), columns):
        row_tracks = tracks[start : start + columns]
        cells = st.columns(columns)
        for cell, track in zip(cells, row_tracks):
            with cell:
                if _show_cover(track):
                    clicked = track
    return clicked


def save_form(default_name: str) -> tuple[str, bool]:
    """Show an editable name and a save button; return (name, confirmed)."""
    name = st.text_input("Playlist name", value=default_name)
    confirmed = st.button("Save", disabled=not name.strip())
    return name.strip(), confirmed
