"""Shared Streamlit widgets used by several views."""

import streamlit as st

from src.spotify.models import Track

TRACK_URL = "https://open.spotify.com/track/{track_id}"

COVER_HEIGHT = 176  # fixed height for the cover, so every card lines up
TITLE_HEIGHT = 70  # fixed height for the title, up to two lines
SUBTITLE_HEIGHT = 40  # fixed height for the line under the title
STRIP_COVER_SIZE = 70  # cover width in the gradient preview


def card(image_url: str | None, title: str, subtitle: str):
    """Draw a card (cover, title, subtitle) and return it for buttons.

    All three zones have a fixed height, so every card in a row is the same size
    and whatever the caller adds below (buttons) stays aligned.
    """
    box = st.container(border=True)
    with box.container(height=COVER_HEIGHT, border=False):
        if image_url:
            st.image(image_url, width="stretch")
        else:
            st.markdown("# 💚")  # stand-in for a cover the item does not have
    with box.container(height=TITLE_HEIGHT, border=False):
        st.markdown(f"**{title}**")
    with box.container(height=SUBTITLE_HEIGHT, border=False):
        st.caption(subtitle)
    return box


def cover_grid(tracks: list[Track], columns: int = 7) -> None:
    """Show tracks as cards, each linking to its track on Spotify."""
    for start in range(0, len(tracks), columns):
        row = tracks[start : start + columns]
        for cell, track in zip(st.columns(columns), row):
            with cell:
                box = card(track.image_url, track.name, ", ".join(track.artists))
                box.link_button(
                    "Listen", TRACK_URL.format(track_id=track.id), width="stretch"
                )


def cover_strip(tracks: list[Track]) -> None:
    """Show small covers in order, on as many rows as needed."""
    with st.container(horizontal=True, gap="small"):
        for track in tracks:
            url = TRACK_URL.format(track_id=track.id)
            st.image(track.image_url, width=STRIP_COVER_SIZE, link=url)


def save_form(default_name: str) -> tuple[str, bool]:
    """Show an editable name and a save button; return (name, confirmed)."""
    name = st.text_input("Playlist name", value=default_name)
    # the key keeps the Save buttons of different tabs apart
    confirmed = st.button("Save", key=f"save_{default_name}", disabled=not name.strip())
    return name.strip(), confirmed
