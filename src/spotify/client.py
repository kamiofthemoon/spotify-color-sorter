"""The only module that calls the Spotify Web API."""

import spotipy

from src.spotify.auth import create_spotify
from src.spotify.models import (
    Playlist,
    Track,
    parse_playlist,
    parse_track,
    pick_image_url,
)

PAGE_SIZE = 50  # max items per read request
BATCH_SIZE = 100  # max URIs per write request


class SpotifyClient:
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

    def liked_tracks(self) -> list[Track]:
        """All usable tracks from Liked Songs."""
        page = self._sp.current_user_saved_tracks(limit=PAGE_SIZE)
        return self._parse_tracks(self._all_items(page))

    def playlists(self) -> list[Playlist]:
        """All playlists in the user's library."""
        page = self._sp.current_user_playlists(limit=PAGE_SIZE)
        playlists = [parse_playlist(item) for item in self._all_items(page)]
        return [p for p in playlists if p is not None]

    def playlist_tracks(self, playlist_id: str) -> list[Track]:
        """Usable tracks of a playlist, in order."""
        page = self._sp.playlist_items(playlist_id, limit=PAGE_SIZE)
        return self._parse_tracks(self._all_items(page))

    def playlist_uris(self, playlist_id: str) -> list[str | None]:
        """URIs of all items in playlist order, for reordering.

        Duplicates, episodes and local files are kept so that positions
        match the playlist exactly; a null item gives None.
        """
        page = self._sp.playlist_items(playlist_id, limit=PAGE_SIZE)
        uris = []
        for entry in self._all_items(page):
            data = entry or {}
            item = data.get("item") or data.get("track")
            uris.append(item["uri"] if item else None)
        return uris

    def snapshot_id(self, playlist_id: str) -> str:
        """Current snapshot_id (version) of a playlist."""
        return self._sp.playlist(playlist_id, fields="snapshot_id")["snapshot_id"]

    def album_image_url(self, album_id: str) -> str | None:
        """URL of an album's cover, or None if it has none."""
        return pick_image_url(self._sp.album(album_id).get("images"))

    def create_playlist(self, name: str, description: str = "") -> str:
        """Create a private playlist and return its id."""
        # spotipy still uses the removed POST /users/{id}/playlists
        playlist = self._sp._post(  # pylint: disable=protected-access
            "me/playlists",
            payload={"name": name, "description": description, "public": False},
        )
        return playlist["id"]

    def add_tracks(self, playlist_id: str, uris: list[str]) -> None:
        """Append tracks to a playlist, 100 per request, in order."""
        for start in range(0, len(uris), BATCH_SIZE):
            self._sp.playlist_add_items(playlist_id, uris[start : start + BATCH_SIZE])

    def replace_tracks(self, playlist_id: str, uris: list[str]) -> None:
        """Replace the whole content of a playlist (for generated playlists)."""
        self._sp.playlist_replace_items(playlist_id, uris[:BATCH_SIZE])
        self.add_tracks(playlist_id, uris[BATCH_SIZE:])

    def reorder(
        self, playlist_id: str, range_start: int, insert_before: int, snapshot_id: str
    ) -> str:
        """Move one item and return the playlist's new snapshot_id.

        insert_before is a position in the order before the move.
        """
        result = self._sp.playlist_reorder_items(
            playlist_id,
            range_start=range_start,
            insert_before=insert_before,
            snapshot_id=snapshot_id,
        )
        return result["snapshot_id"]

    def _all_items(self, page: dict) -> list[dict]:
        """Follow pagination and return the items of all pages."""
        items = []
        while page:
            items.extend(page["items"])
            page = self._sp.next(page)
        return items

    @staticmethod
    def _parse_tracks(items: list[dict]) -> list[Track]:
        """Parse page items into Tracks, dropping unusable ones."""
        tracks = [parse_track(item) for item in items]
        return [t for t in tracks if t is not None]
