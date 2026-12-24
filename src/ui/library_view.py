"""Library view: a grid of the user's playlists, Liked Songs first."""

import streamlit as st

from src.spotify.client import SpotifyClient
from src.spotify.models import LIKED_SONGS_ID, Playlist

COLUMNS = 8
NAME_LIMIT = 40  # keep names to about two lines
PLAYLIST_URL = "https://open.spotify.com/playlist/{playlist_id}"
LIKED_SONGS_URL = "https://open.spotify.com/collection/tracks"


def _short(name: str) -> str:
    """Cut a long name to about two lines, ending with an ellipsis."""
    return name if len(name) <= NAME_LIMIT else name[: NAME_LIMIT - 1] + "…"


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


def _buttons(cell, playlist: Playlist) -> None:
    """Draw 'Open' and 'Listen' side by side inside one cell."""
    open_col, listen_col = cell.columns(2)
    if open_col.button("Open", key=f"open_{playlist.id}", width="stretch"):
        st.session_state.selected = playlist
        st.rerun()
    listen_col.link_button("Listen", _spotify_url(playlist), width="stretch")


def _playlist_row(playlists: list[Playlist]) -> None:
    """Draw one row: names, then covers, then the buttons, each aligned."""
    for cell, playlist in zip(st.columns(COLUMNS), playlists):
        cell.caption(_short(playlist.name))
    for cell, playlist in zip(st.columns(COLUMNS), playlists):
        if playlist.image_url:
            cell.image(playlist.image_url, width="stretch")
    for cell, playlist in zip(st.columns(COLUMNS), playlists):
        _buttons(cell, playlist)


def render(client: SpotifyClient) -> None:
    """Show Liked Songs and all playlists in a grid; any can be opened."""
    st.header("Your library")
    playlists = [LIKED_SONGS] + client.playlists()
    for start in range(0, len(playlists), COLUMNS):
        _playlist_row(playlists[start : start + COLUMNS])
