from src.spotify.client import SpotifyClient
from tests.test_models import api_playlist, api_track


class FakeSpotify:
    """Imitates spotipy: every listing returns the same pages, linked by 'next'."""

    def __init__(self, items, page_size=2):
        chunks = [items[i : i + page_size] for i in range(0, len(items), page_size)]
        self.pages = [
            {"items": chunk, "next": i + 1 < len(chunks)}
            for i, chunk in enumerate(chunks)
        ]
        self.posted = []  # (url, payload) of each POST
        self.added = []  # (playlist_id, uris) of each add request
        self.replaced = []  # (playlist_id, uris) of each replace request
        self.reordered = []  # keyword arguments of each reorder request

    def next(self, page):
        """Return the page after the given one, or None."""
        index = self.pages.index(page)
        return self.pages[index + 1] if page["next"] else None

    def current_user(self):
        """Return a fixed user."""
        return {"id": "me"}

    def current_user_saved_tracks(self, **_kwargs):
        """First page of Liked Songs."""
        return self.pages[0]

    def current_user_playlists(self, **_kwargs):
        """First page of playlists."""
        return self.pages[0]

    def playlist_items(self, _playlist_id, **_kwargs):
        """First page of a playlist's items."""
        return self.pages[0]

    def _post(self, url, payload=None):
        """Record a POST request and return a created playlist."""
        self.posted.append((url, payload))
        return {"id": "new"}

    def playlist_add_items(self, playlist_id, items):
        """Record one add request."""
        self.added.append((playlist_id, list(items)))

    def playlist_replace_items(self, playlist_id, items):
        """Record one replace request."""
        self.replaced.append((playlist_id, list(items)))

    def playlist_reorder_items(self, playlist_id, **kwargs):
        """Record one reorder request and return a new snapshot."""
        self.reordered.append((playlist_id, kwargs))
        return {"snapshot_id": "snap2"}

    def playlist(self, _playlist_id, **_kwargs):
        """Playlist details, here only its snapshot_id."""
        return {"snapshot_id": "snap1"}

    def album(self, _album_id):
        """Album details, here only its cover in two sizes."""
        return {
            "images": [
                {"url": "big", "width": 640},
                {"url": "medium", "width": 300},
            ]
        }


def test_user_id():
    assert SpotifyClient(FakeSpotify([])).user_id == "me"


def test_liked_tracks_reads_all_pages_and_skips_unusable():
    items = [
        {"track": api_track(id="t1")},
        {"track": api_track(id="t2")},
        {"track": api_track(type="episode")},
        None,
        {"track": api_track(id="t3")},
    ]
    tracks = SpotifyClient(FakeSpotify(items)).liked_tracks()
    assert [t.id for t in tracks] == ["t1", "t2", "t3"]


def test_playlist_tracks_reads_item_key():
    items = [{"item": api_track(id="t1")}, {"item": api_track(is_local=True)}]
    tracks = SpotifyClient(FakeSpotify(items)).playlist_tracks("p1")
    assert [t.id for t in tracks] == ["t1"]


def test_playlists_skip_null():
    items = [api_playlist(id="p1"), None, api_playlist(id="p2")]
    playlists = SpotifyClient(FakeSpotify(items)).playlists()
    assert [p.id for p in playlists] == ["p1", "p2"]


def test_playlist_uris_keeps_every_position():
    items = [
        {"item": api_track(uri="spotify:track:a")},
        {"item": api_track(uri="spotify:track:a")},
        {"item": api_track(type="episode", uri="spotify:episode:e")},
        {"item": None},
        {"item": api_track(is_local=True, uri="spotify:local:x")},
    ]
    uris = SpotifyClient(FakeSpotify(items)).playlist_uris("p1")
    assert uris == [
        "spotify:track:a",
        "spotify:track:a",
        "spotify:episode:e",
        None,
        "spotify:local:x",
    ]


def test_create_playlist_is_private():
    fake = FakeSpotify([])
    assert SpotifyClient(fake).create_playlist("Red", "From Liked Songs") == "new"
    expected = {"name": "Red", "description": "From Liked Songs", "public": False}
    assert fake.posted == [("me/playlists", expected)]


def test_add_tracks_in_batches_of_100():
    fake = FakeSpotify([])
    uris = [f"spotify:track:{i}" for i in range(250)]
    SpotifyClient(fake).add_tracks("p1", uris)
    assert [len(batch) for _, batch in fake.added] == [100, 100, 50]
    assert [uri for _, batch in fake.added for uri in batch] == uris


def test_add_tracks_with_no_uris():
    fake = FakeSpotify([])
    SpotifyClient(fake).add_tracks("p1", [])
    assert not fake.added


def test_replace_tracks_in_batches_of_100():
    fake = FakeSpotify([])
    uris = [f"spotify:track:{i}" for i in range(250)]
    SpotifyClient(fake).replace_tracks("p1", uris)
    assert fake.replaced == [("p1", uris[:100])]
    assert [len(batch) for _, batch in fake.added] == [100, 50]


def test_replace_tracks_with_no_uris():
    fake = FakeSpotify([])
    SpotifyClient(fake).replace_tracks("p1", [])
    assert fake.replaced == [("p1", [])]
    assert not fake.added


def test_reorder_sends_positions_and_returns_new_snapshot():
    fake = FakeSpotify([])
    new_snapshot = SpotifyClient(fake).reorder(
        "p1", range_start=0, insert_before=3, snapshot_id="snap1"
    )
    assert new_snapshot == "snap2"
    expected = {"range_start": 0, "insert_before": 3, "snapshot_id": "snap1"}
    assert fake.reordered == [("p1", expected)]


def test_snapshot_id():
    assert SpotifyClient(FakeSpotify([])).snapshot_id("p1") == "snap1"


def test_album_image_url():
    assert SpotifyClient(FakeSpotify([])).album_image_url("a1") == "medium"
