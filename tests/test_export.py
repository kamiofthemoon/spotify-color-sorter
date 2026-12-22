import pytest

from src.sorting.reorder import Move, apply_moves
from src.services.export import Exporter
from src.storage.database import connect
from tests.test_models import make_playlist, make_track


class FakeClient:
    """Imitates SpotifyClient: playlists kept in memory as lists of URIs."""

    def __init__(self):
        self.contents = {}  # playlist id -> list of URIs
        self._created = 0  # ids are never reused, like in Spotify
        self.versions = {}  # playlist id -> number of reorders
        self.reorder_calls = 0

    def playlists(self):
        """Playlists still in the library."""
        return [make_playlist(id=playlist_id) for playlist_id in self.contents]

    def create_playlist(self, name, description=""):  # pylint: disable=unused-argument
        """Create an empty playlist with a new id."""
        self._created += 1
        playlist_id = f"new{self._created}"
        self.contents[playlist_id] = []
        return playlist_id

    def add_tracks(self, playlist_id, new_uris):
        """Append URIs."""
        self.contents[playlist_id].extend(new_uris)

    def replace_tracks(self, playlist_id, new_uris):
        """Replace all URIs."""
        self.contents[playlist_id] = list(new_uris)

    def playlist_uris(self, playlist_id):
        """All items, in order."""
        return list(self.contents[playlist_id])

    def snapshot_id(self, playlist_id):
        """A snapshot id that changes after every reorder."""
        return f"{playlist_id}-v{self.versions.get(playlist_id, 0)}"

    def reorder(self, playlist_id, range_start, insert_before, snapshot_id):
        """Move one item, checking the snapshot like Spotify does."""
        assert snapshot_id == self.snapshot_id(playlist_id), "stale snapshot_id"
        move = Move(range_start, insert_before)
        self.contents[playlist_id] = apply_moves(self.contents[playlist_id], [move])
        self.versions[playlist_id] = self.versions.get(playlist_id, 0) + 1
        self.reorder_calls += 1
        return self.snapshot_id(playlist_id)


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


# reorder_original and undo_reorder


MIXED = make_playlist(id="mixed")


def uris(*ids):
    """Track URIs for the given ids."""
    return [f"spotify:track:{track_id}" for track_id in ids]


def test_reorder_follows_the_given_order(exporter, client):
    client.contents["mixed"] = uris("a", "b", "c", "d")
    exporter.reorder_original(MIXED, tracks("c", "a", "d", "b"))
    assert client.contents["mixed"] == uris("c", "a", "d", "b")


def test_other_items_go_to_the_end(exporter, client):
    episode = "spotify:episode:e"
    client.contents["mixed"] = [episode, *uris("a", "b"), None, "spotify:local:x"]
    exporter.reorder_original(MIXED, tracks("b", "a"))
    expected = [*uris("b", "a"), episode, None, "spotify:local:x"]
    assert client.contents["mixed"] == expected


def test_reorder_uses_the_fewest_moves(exporter, client):
    client.contents["mixed"] = uris("a", "b", "c", "d", "e")
    exporter.reorder_original(MIXED, tracks("b", "c", "a", "e", "d"))
    assert client.reorder_calls == 2


def test_nothing_to_do_saves_nothing(exporter, client):
    client.contents["mixed"] = uris("a", "b")
    exporter.reorder_original(MIXED, tracks("a", "b"))
    assert client.reorder_calls == 0
    assert not exporter.can_undo(MIXED)


def test_undo_restores_the_original_order(exporter, client):
    original = uris("a", "b", "c", "d")
    client.contents["mixed"] = list(original)
    exporter.reorder_original(MIXED, tracks("d", "c", "b", "a"))
    assert exporter.can_undo(MIXED)
    exporter.undo_reorder(MIXED)
    assert client.contents["mixed"] == original
    assert not exporter.can_undo(MIXED)


def test_two_undos_go_back_step_by_step(exporter, client):
    client.contents["mixed"] = uris("a", "b", "c")
    exporter.reorder_original(MIXED, tracks("b", "a", "c"))
    exporter.reorder_original(MIXED, tracks("c", "b", "a"))
    exporter.undo_reorder(MIXED)
    assert client.contents["mixed"] == uris("b", "a", "c")
    exporter.undo_reorder(MIXED)
    assert client.contents["mixed"] == uris("a", "b", "c")


def test_liked_songs_cannot_be_reordered(exporter):
    with pytest.raises(ValueError):
        exporter.reorder_original(LIKED, tracks("a"))


def test_reorder_refuses_tracks_not_in_the_playlist(exporter, client):
    client.contents["mixed"] = uris("a", "b")
    with pytest.raises(ValueError):
        exporter.reorder_original(MIXED, tracks("a", "z"))


def test_undo_refuses_a_changed_playlist(exporter, client):
    client.contents["mixed"] = uris("a", "b")
    exporter.reorder_original(MIXED, tracks("b", "a"))
    client.contents["mixed"].append("spotify:track:new")
    with pytest.raises(ValueError):
        exporter.undo_reorder(MIXED)


def test_undo_without_reorder_is_refused(exporter):
    with pytest.raises(ValueError):
        exporter.undo_reorder(MIXED)
