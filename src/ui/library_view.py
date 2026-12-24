"""Library view: a grid of the user's playlists, Liked Songs first."""

import streamlit as st

from src.spotify.client import SpotifyClient
from src.spotify.models import LIKED_SONGS_ID, Playlist
from src.ui.components import card

COLUMNS = 6
PLAYLIST_URL = "https://open.spotify.com/playlist/{playlist_id}"
LIKED_SONGS_URL = "https://open.spotify.com/collection/tracks"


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


def _spotify_url(playlist: Playlist) -> str:
    """Spotify URL of the playlist, or of the Liked Songs page."""
    if playlist.id == LIKED_SONGS_ID:
        return LIKED_SONGS_URL
    return PLAYLIST_URL.format(playlist_id=playlist.id)


def _details(playlist: Playlist) -> str:
    """Small line under the name: the number of tracks."""
    if playlist.id == LIKED_SONGS_ID:
        return "Your saved tracks"
    unit = "track" if playlist.track_count == 1 else "tracks"
    return f"{playlist.track_count} {unit}"


def _card(playlist: Playlist) -> None:
    """Draw one playlist card: cover, name, track count and the two buttons."""
    box = card(playlist.image_url, playlist.name, _details(playlist))
    open_col, listen_col = box.columns(2)
    if open_col.button("Open", key=f"open_{playlist.id}", width="stretch"):
        st.session_state.selected = playlist
        st.rerun()
    listen_col.link_button("Listen", _spotify_url(playlist), width="stretch")


def render(client: SpotifyClient) -> None:
    """Show Liked Songs and all playlists as cards; any can be opened."""
    st.header("Your library")
    playlists = [LIKED_SONGS] + client.playlists()
    for start in range(0, len(playlists), COLUMNS):
        row = playlists[start : start + COLUMNS]
        for cell, playlist in zip(st.columns(COLUMNS), row):
            with cell:
                _card(playlist)
