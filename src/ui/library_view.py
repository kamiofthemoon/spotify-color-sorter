"""Library view: a grid of the user's playlists, Liked Songs first."""

import streamlit as st

from src.spotify.client import SpotifyClient
from src.spotify.models import LIKED_SONGS_ID, Playlist

COLUMNS = 4

# A stand-in for Liked Songs, which is not a real playlist in the API.
LIKED_SONGS = Playlist(
    id=LIKED_SONGS_ID,
    name="Liked Songs",
    owner_id="",
    collaborative=False,
    track_count=0,
    image_url=None,
    snapshot_id="",
)


def _open(playlist: Playlist, user_id: str) -> None:
    """Draw one playlist card with an Open button, disabled if read-only."""
    st.subheader(playlist.name)
    if playlist.image_url:
        st.image(playlist.image_url, width="stretch")
    can_open = playlist.id == LIKED_SONGS_ID or playlist.can_modify(user_id)
    if st.button("Open", key=f"playlist_{playlist.id}", disabled=not can_open):
        st.session_state.selected = playlist
        st.rerun()


def render(client: SpotifyClient) -> None:
    """Show Liked Songs and all playlists in a grid."""
    st.header("Your library")
    playlists = [LIKED_SONGS] + client.playlists()
    user_id = client.user_id
    for start in range(0, len(playlists), COLUMNS):
        cells = st.columns(COLUMNS)
        for cell, playlist in zip(cells, playlists[start : start + COLUMNS]):
            with cell:
                _open(playlist, user_id)
