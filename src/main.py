"""Entry point: page setup, Spotify client, database and navigation."""

import sqlite3

import spotipy
import streamlit as st

from src.services.session import log_out
from src.spotify.client import SpotifyClient
from src.storage import database
from src.ui import library_view, playlist_view

PAGE_TITLE = "Spotify Color Sorter"
PAGE_ICON = "🎨"


@st.cache_resource
def get_client() -> SpotifyClient:
    """Create the Spotify client once and reuse it across reruns."""
    return SpotifyClient()


@st.cache_resource
def get_connection() -> sqlite3.Connection:
    """Open the database once and reuse it across reruns."""
    return database.connect()


def connect() -> SpotifyClient:
    """Return a ready client, or show the reason and stop the app."""
    try:
        return get_client()
    except RuntimeError as err:
        st.error(str(err))
    except spotipy.SpotifyException as err:
        # 401: bad token, 403: user not in the allowlist or missing scope
        if err.http_status == 401:
            st.error("Login failed (401): the token is invalid. Please sign in again.")
        elif err.http_status == 403:
            st.error(
                "Access denied (403): this account is not on the app's allowlist "
                "(max. 5 users) or a required scope is missing."
            )
        elif err.http_status == 429:
            st.error(
                "Too many requests (429): Spotify is rate limiting. Try again later."
            )
        else:
            st.error(f"Spotify error {err.http_status}: {err.msg}")
    st.stop()


def show_page(client: SpotifyClient, conn: sqlite3.Connection) -> None:
    """Show either the library or the selected playlist."""
    selected = st.session_state.get("selected")
    if selected is None:
        library_view.render(client)
    else:
        playlist_view.render(client, selected, conn)


def _log_out(conn: sqlite3.Connection) -> None:
    """Forget the login and local data, then reload a fresh session."""
    log_out(conn)
    st.session_state.clear()
    st.cache_resource.clear()  # drop the cached client and connection
    st.rerun()


def _header(conn: sqlite3.Connection) -> None:
    """Show the title on the left and Log out on the right, on one line."""
    with st.container(
        horizontal=True,
        horizontal_alignment="distribute",
        vertical_alignment="center",
    ):
        st.title(f"{PAGE_ICON} {PAGE_TITLE}", width="content")
        if st.button("Log out"):
            _log_out(conn)


def main() -> None:
    """Set up the page and show it."""
    st.set_page_config(page_title=PAGE_TITLE, page_icon=PAGE_ICON, layout="wide")

    conn = get_connection()
    _header(conn)
    show_page(connect(), conn)


if __name__ == "__main__":
    main()
