"""Helpers shared by several test modules."""

from src.spotify.models import Track


def make_track(track_id, album_id, image_url="https://example.com/cover.jpg"):
    """Track for tests; only id, album_id and image_url matter here."""
    return Track(
        id=track_id,
        uri=f"spotify:track:{track_id}",
        name=f"Track {track_id}",
        artists=("Test Artist",),
        album_id=album_id,
        album_name=f"Album {album_id}",
        image_url=image_url,
    )
