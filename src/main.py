"""Entry point: page setup, Spotify client, database and navigation."""

import spotipy
import streamlit as st

from src.spotify.auth import create_spotify
from src.spotify.client import SpotifyClient

PAGE_TITLE = "Spotify Color Sorter"
PAGE_ICON = "🎨"


@st.cache_resource
def get_client() -> SpotifyClient:
    """Create the Spotify client once and reuse it across reruns."""
    return SpotifyClient(create_spotify())


@st.cache_resource
def setup_database():
    """Open the database once per session; a no-op until storage exists."""
    try:
        from src.storage import database  # pylint: disable=import-outside-toplevel

        connect_db = getattr(database, "connect", None)
    except ImportError:
        connect_db = None
    return connect_db() if connect_db else None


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


def show_library(client: SpotifyClient) -> None:
    """Render the library grid, or a stub until the view exists."""
    try:
        from src.ui import library_view  # pylint: disable=import-outside-toplevel

        render = getattr(library_view, "render", None)
    except ImportError:
        render = None
    if render is None:
        st.info("Library view not implemented yet.")
        return
    render(client)


def show_playlist(client: SpotifyClient, playlist) -> None:
    """Render a single playlist, or a stub until the view exists."""
    try:
        from src.ui import playlist_view  # pylint: disable=import-outside-toplevel

        render = getattr(playlist_view, "render", None)
    except ImportError:
        render = None
    if render is None:
        st.info(f"Playlist view not implemented yet: {getattr(playlist, 'name', '')}")
        if st.button("← Back to library"):
            st.session_state.selected = None
            st.rerun()
        return
    render(client, playlist)


def main() -> None:
    """Set up the page and show either the library or a single playlist."""
    st.set_page_config(page_title=PAGE_TITLE, page_icon=PAGE_ICON, layout="wide")
    st.title(f"{PAGE_ICON} {PAGE_TITLE}")

    client = connect()
    setup_database()

    selected = st.session_state.get("selected")
    if selected is None:
        show_library(client)
    else:
        show_playlist(client, selected)


if __name__ == "__main__":
    main()
