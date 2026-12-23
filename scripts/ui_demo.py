"""Run the UI with a fake Spotify account and the real services.

Needs internet for the demo covers, but no Spotify login.

Run from the project root:
    python -m streamlit run scripts/ui_demo.py
"""

import streamlit as st

from src.spotify.models import Playlist, Track
from src.storage import database
from src.ui import library_view, playlist_view

PLAYLISTS = [
    Playlist("p1", "My mix", "me", False, 12, None, "s1"),
    Playlist("p2", "Shared with me", "other", False, 12, None, "s2"),
]
TRACKS = [
    Track(
        id=f"t{i}",
        uri=f"spotify:track:t{i}",
        name=f"Song {i}",
        artists=("Demo Artist",),
        album_id=f"a{i}",
        album_name=f"Album {i}",
        image_url=f"https://picsum.photos/seed/{i}/300",
    )
    for i in range(12)
]


class DemoClient:
    """A Spotify client that returns canned data."""

    user_id = "me"

    def playlists(self):
        """Return the demo playlists."""
        return PLAYLISTS

    def liked_tracks(self):
        """Return the demo tracks."""
        return TRACKS

    def playlist_tracks(self, _playlist_id):
        """Return the demo tracks, whatever the playlist."""
        return TRACKS


@st.cache_resource
def get_connection():
    """Keep one in-memory database across reruns."""
    return database.connect(":memory:")


def main() -> None:
    """Route between the library and a playlist, like the real main.py."""
    st.set_page_config(page_title="UI demo", page_icon="🎨", layout="wide")
    st.title("🎨 Spotify Color Sorter — UI demo (fake account)")

    client = DemoClient()
    selected = st.session_state.get("selected")
    if selected is None:
        library_view.render(client)
    else:
        playlist_view.render(client, selected, get_connection())


main()
