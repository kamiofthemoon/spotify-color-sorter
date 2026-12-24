"""Shared Streamlit widgets used by several views."""

from collections.abc import Iterator

import streamlit as st

from src.spotify.models import Track

TRACK_URL = "https://open.spotify.com/track/{track_id}"

# fixed heights (px) keep the cards of a row aligned
COVER_HEIGHT = 176
TITLE_HEIGHT = 70
SUBTITLE_HEIGHT = 40
STRIP_COVER_SIZE = 70


def grid_cells(items: list, columns: int) -> Iterator[tuple]:
    """Yield (cell, item) pairs, filling a grid row by row."""
    for start in range(0, len(items), columns):
        yield from zip(st.columns(columns), items[start : start + columns])


def card(image_url: str | None, title: str, subtitle: str):
    """Draw a card and return it, so the caller can add buttons."""
    box = st.container(border=True)
    with box.container(height=COVER_HEIGHT, border=False):
        if image_url:
            st.image(image_url, width="stretch")
        else:
            st.markdown("# 💚")
    with box.container(height=TITLE_HEIGHT, border=False):
        st.markdown(f"**{title}**")
    with box.container(height=SUBTITLE_HEIGHT, border=False):
        st.caption(subtitle)
    return box


def cover_grid(tracks: list[Track], columns: int = 7) -> None:
    """Show tracks as cards, each linking to its track on Spotify."""
    for cell, track in grid_cells(tracks, columns):
        with cell:
            box = card(track.image_url, track.name, ", ".join(track.artists))
        url = TRACK_URL.format(track_id=track.id)
        box.link_button("Listen", url, width="stretch")


def cover_strip(tracks: list[Track]) -> None:
    """Show small covers in order, on as many rows as needed."""
    with st.container(horizontal=True, gap="small"):
        for track in tracks:
            url = TRACK_URL.format(track_id=track.id)
            st.image(track.image_url, width=STRIP_COVER_SIZE, link=url)


def save_form(result, exporter, color_key: str, tracks: list[Track]) -> None:
    """Show an editable name and a button that saves the tracks as a playlist."""
    default_name = f"{result.source.name} · {color_key}"
    name = st.text_input("Playlist name", value=default_name).strip()
    if st.button("Save", key=f"save_{color_key}", disabled=not name):
        exporter.save_as_new(result.source, color_key, tracks, name)
        st.success(f"Saved “{name}”.")
