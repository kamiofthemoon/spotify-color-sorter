"""Shared Streamlit widgets used by several views."""

import streamlit as st

from src.spotify.models import Track

TRACK_URL = "https://open.spotify.com/track/{track_id}"


def _cover_row(tracks: list[Track], columns: int) -> None:
    """Draw one row: covers, then labels, then Open links, each aligned."""
    for cell, track in zip(st.columns(columns), tracks):
        cell.image(track.image_url, width="stretch")
    for cell, track in zip(st.columns(columns), tracks):
        cell.caption(f"{track.name} — {', '.join(track.artists)}")
    for cell, track in zip(st.columns(columns), tracks):
        cell.link_button("Open", TRACK_URL.format(track_id=track.id))


def cover_grid(tracks: list[Track], columns: int = 5) -> None:
    """Show covers in a grid, each linking to its track on Spotify."""
    for start in range(0, len(tracks), columns):
        _cover_row(tracks[start : start + columns], columns)


def cover_strip(tracks: list[Track]) -> None:
    """Show covers in a single horizontal row, each linking to its track."""
    cells = st.columns(len(tracks)) if tracks else []
    for cell, track in zip(cells, tracks):
        url = TRACK_URL.format(track_id=track.id)
        cell.image(track.image_url, width="stretch", link=url)


def save_form(default_name: str) -> tuple[str, bool]:
    """Show an editable name and a save button; return (name, confirmed)."""
    name = st.text_input("Playlist name", value=default_name)
    # the key keeps the Save buttons of different tabs apart
    confirmed = st.button("Save", key=f"save_{default_name}", disabled=not name.strip())
    return name.strip(), confirmed
