"""Shared Streamlit widgets used by several views."""

from textwrap import shorten

from PIL import Image
import streamlit as st

from src.spotify.models import Track

TRACK_URL = "https://open.spotify.com/track/{track_id}"

NO_COVER = Image.new("RGB", (300, 300), "#1db954")  # square, like real covers

# fixed sizes (px) keep the cards aligned and in proportion to their text
CARD_WIDTH = 194
COVER_SIZE = 164
MAX_TITLE_LENGTH = 40
MAX_SUBTITLE_LENGTH = 26
STRIP_COVER_SIZE = 55


def card(image_url: str | None, title: str, subtitle: str):
    """Draw a card and return it, so the caller can add buttons."""
    box = st.container(border=True, width=CARD_WIDTH, height="stretch", gap="xsmall")
    with box.container(height=COVER_SIZE, border=False, vertical_alignment="center"):
        st.image(image_url or NO_COVER, width="stretch")
    title = shorten(title, MAX_TITLE_LENGTH, placeholder="…") or "Untitled"
    subtitle = shorten(subtitle, MAX_SUBTITLE_LENGTH, placeholder="…")
    box.container(height="stretch").markdown(f"**{title}**")
    box.caption(subtitle)
    return box


def cover_grid(tracks: list[Track]) -> None:
    """Show tracks as cards, each linking to its track on Spotify."""
    with st.container(horizontal=True):
        for track in tracks:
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
