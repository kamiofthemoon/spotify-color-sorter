"""Entry point: page setup, Spotify client, database and navigation."""

import sqlite3

import requests
import spotipy
import streamlit as st

from src.services.session import log_out
from src.spotify.client import SpotifyClient
from src.storage import database
from src.ui import library_view, playlist_view

PAGE_TITLE = "Spotify Color Sorter"
PAGE_ICON = "🎨"

ERROR_MESSAGES = {
    401: "Your login expired. Log out and log in again.",
    403: "Access denied. Your account may not be on the app's allowlist.",
    429: "Too many requests. Wait a little, then try again.",
}


@st.cache_resource
def get_client() -> SpotifyClient:
    """Create the Spotify client once and reuse it across reruns."""
    return SpotifyClient()


@st.cache_resource
def get_connection() -> sqlite3.Connection:
    """Open the database once and reuse it across reruns."""
    return database.connect()


def connect() -> SpotifyClient:
    """Return the client, or show what is missing from .env and stop."""
    try:
        return get_client()
    except RuntimeError as err:
        st.error(str(err))
        st.stop()


def show_page(client: SpotifyClient, conn: sqlite3.Connection) -> None:
    """Show either the library or the selected playlist."""
    selected = st.session_state.get("selected")
    if selected is None:
        library_view.render(client)
    else:
        playlist_view.render(client, selected, conn)


def _log_out(conn: sqlite3.Connection) -> None:
    """Forget the login and local data, then wait for a new login."""
    log_out(conn)
    st.session_state.clear()
    st.cache_resource.clear()  # drop the cached client and connection
    st.success("You are logged out.")
    st.button("Log in again")  # any click runs the app again
    st.stop()


def _header() -> bool:
    """Show the title and Log out on one line; True if Log out was clicked."""
    with st.container(
        horizontal=True,
        horizontal_alignment="distribute",
        vertical_alignment="center",
    ):
        st.title(f"{PAGE_ICON} {PAGE_TITLE}", width="content")
        return st.button("Log out")


def main() -> None:
    """Set up the page and show it; Spotify errors become messages."""
    st.set_page_config(page_title=PAGE_TITLE, page_icon=PAGE_ICON, layout="wide")

    conn = get_connection()
    if _header():
        _log_out(conn)

    try:
        show_page(connect(), conn)
    except spotipy.SpotifyException as err:
        default = f"Spotify error {err.http_status}: {err.msg}"
        st.error(ERROR_MESSAGES.get(err.http_status, default))
    except (spotipy.SpotifyOauthError, requests.RequestException):
        st.error("Cannot reach Spotify. Check your connection and try again.")

    st.caption("Content provided by Spotify")


if __name__ == "__main__":
    main()
