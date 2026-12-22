import pytest

from src.services.export import Exporter
from src.storage.database import connect
from tests.test_models import make_playlist, make_track


class FakeClient:
    """Imitates SpotifyClient: playlists kept in memory as lists of URIs."""

    def __init__(self):
        self.contents = {}  # playlist id -> list of URIs
        self._created = 0  # ids are never reused, like in Spotify

    def playlists(self):
        """Playlists still in the library."""
        return [make_playlist(id=playlist_id) for playlist_id in self.contents]

    def create_playlist(self, name, description=""):  # pylint: disable=unused-argument
        """Create an empty playlist with a new id."""
        self._created += 1
        playlist_id = f"new{self._created}"
        self.contents[playlist_id] = []
        return playlist_id

    def add_tracks(self, playlist_id, uris):
        """Append URIs."""
        self.contents[playlist_id].extend(uris)

    def replace_tracks(self, playlist_id, uris):
        """Replace all URIs."""
        self.contents[playlist_id] = list(uris)


LIKED = make_playlist(id="liked", name="Liked Songs")


@pytest.fixture(name="client")
def fixture_client():
    """An empty fake Spotify library."""
    return FakeClient()


@pytest.fixture(name="exporter")
def fixture_exporter(client):
    """An Exporter on the fake client and an in-memory database."""
    return Exporter(client, connect(":memory:"))


def tracks(*ids):
    """Tracks with the given ids (and matching URIs)."""
    return [
        make_track(id=track_id, uri=f"spotify:track:{track_id}") for track_id in ids
    ]


# save_as_new


def test_save_as_new_creates_a_playlist(exporter, client):
    playlist_id = exporter.save_as_new(LIKED, "Red", tracks("a", "b"), "Red")
    assert client.contents[playlist_id] == ["spotify:track:a", "spotify:track:b"]


def test_saving_again_updates_the_same_playlist(exporter, client):
    first = exporter.save_as_new(LIKED, "Red", tracks("a", "b"), "Red")
    second = exporter.save_as_new(LIKED, "Red", tracks("c"), "Red")
    assert second == first
    assert len(client.contents) == 1
    assert client.contents[first] == ["spotify:track:c"]


def test_another_color_gets_its_own_playlist(exporter, client):
    red = exporter.save_as_new(LIKED, "Red", tracks("a"), "Red")
    blue = exporter.save_as_new(LIKED, "Blue", tracks("b"), "Blue")
    assert red != blue
    assert len(client.contents) == 2


def test_deleted_playlist_is_created_again(exporter, client):
    first = exporter.save_as_new(LIKED, "Red", tracks("a"), "Red")
    del client.contents[first]  # the user removed it in Spotify
    second = exporter.save_as_new(LIKED, "Red", tracks("b"), "Red")
    assert second != first
    assert client.contents[second] == ["spotify:track:b"]
