"""The only module that calls the Spotify Web API."""

import spotipy

from src.spotify.auth import create_spotify


class SpotifyClient:  # pylint: disable=too-few-public-methods
    """Wraps spotipy and returns our own data classes instead of raw JSON."""

    def __init__(self, sp: spotipy.Spotify | None = None):
        self._sp = sp or create_spotify()
        self._user_id = None

    @property
    def user_id(self) -> str:
        """Id of the logged-in user (asked once, then remembered)."""
        if self._user_id is None:
            self._user_id = self._sp.current_user()["id"]
        return self._user_id

    def _all_items(self, page: dict) -> list[dict]:
        """Follow pagination and return the items of all pages."""
        items = []
        while page:
            items.extend(page["items"])
            page = self._sp.next(page)
        return items
