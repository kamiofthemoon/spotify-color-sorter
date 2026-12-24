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


def _open_clicked(playlist: Playlist) -> None:
    """Remember the chosen playlist and show it."""
    st.session_state.selected = playlist
    st.rerun()


def _playlist_row(playlists: list[Playlist]) -> None:
    """Draw one row: names, then covers, then Open buttons, each aligned."""
    for cell, playlist in zip(st.columns(COLUMNS), playlists):
        cell.subheader(playlist.name)
    for cell, playlist in zip(st.columns(COLUMNS), playlists):
        if playlist.image_url:
            cell.image(playlist.image_url, width="stretch")
    for cell, playlist in zip(st.columns(COLUMNS), playlists):
        if cell.button("Open", key=f"playlist_{playlist.id}"):
            _open_clicked(playlist)


def render(client: SpotifyClient) -> None:
    """Show Liked Songs and all playlists in a grid; any can be opened."""
    st.header("Your library")
    playlists = [LIKED_SONGS] + client.playlists()
    for start in range(0, len(playlists), COLUMNS):
        _playlist_row(playlists[start : start + COLUMNS])
