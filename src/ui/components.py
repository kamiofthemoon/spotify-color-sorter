"""Shared Streamlit widgets used by several views."""

from textwrap import shorten

from PIL import Image
import streamlit as st

from src.colors.conversion import rgb_to_hex
from src.colors.extraction import Palette

from src.spotify.models import Track

TRACK_URL = "https://open.spotify.com/track/{track_id}"

NO_COVER = Image.new("RGB", (300, 300), "#1db954")  # square, like real covers

# fixed sizes (px) keep the cards aligned and in proportion to their text
CARD_WIDTH = 194
COVER_SIZE = 164
MAX_TITLE_LENGTH = 40
MAX_SUBTITLE_LENGTH = 26
STRIP_COVER_SIZE = 55
SWATCH_SIZE = 90
PICK_COVER_SIZE = 90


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


def cover_picker(tracks: list[Track]) -> str | None:
    """Show one clickable cover per album; return the id of the chosen album."""
    chosen = None
    with st.container(horizontal=True, gap="small"):
        seen = set()
        for track in tracks:
            if track.album_id in seen:
                continue
            seen.add(track.album_id)
            with st.container(width=PICK_COVER_SIZE):
                st.image(track.image_url or NO_COVER, width="stretch")
                if st.button("Pick", key=f"pick_{track.album_id}", width="stretch"):
                    chosen = track.album_id
    return chosen


def palette_swatches(palette: Palette) -> str | None:
    """Show the palette's colors; return the HEX of the one clicked, if any."""
    clicked = None
    with st.container(horizontal=True):
        for i, color in enumerate(palette.colors):
            value = rgb_to_hex(color.rgb)
            with st.container(width=SWATCH_SIZE):
                st.image(Image.new("RGB", (SWATCH_SIZE, SWATCH_SIZE // 2), color.rgb))
                if st.button(value, key=f"swatch_{i}", width="stretch"):
                    clicked = value
    return clicked


def save_form(result, exporter, color_key: str, tracks: list[Track]) -> None:
    """Show an editable name and a button that saves the tracks as a playlist."""
    default_name = f"{result.source.name} · {color_key}"
    name = st.text_input("Playlist name", value=default_name).strip()
    if st.button("Save", key=f"save_{color_key}", disabled=not name):
        exporter.save_as_new(result.source, color_key, tracks, name)
        st.success(f"Saved “{name}”.")
