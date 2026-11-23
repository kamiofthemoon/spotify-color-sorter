from src.spotify.client import SpotifyClient


class FakeSpotify:
    """Imitates spotipy: three pages of results, linked by 'next'."""

    def __init__(self):
        self.pages = [
            {"items": [1, 2], "next": "page2"},
            {"items": [3, 4], "next": "page3"},
            {"items": [5], "next": None},
        ]

    def next(self, page):
        """Return the page after the given one, or None."""
        index = self.pages.index(page)
        return self.pages[index + 1] if page["next"] else None

    def current_user(self):
        """Return a fixed user."""
        return {"id": "me"}


def test_all_items_follows_every_page():
    fake = FakeSpotify()
    client = SpotifyClient(fake)
    # pylint: disable-next=protected-access
    assert client._all_items(fake.pages[0]) == [
        1,
        2,
        3,
        4,
        5,
    ]  # pylint: disable=protected-access


def test_user_id():
    assert SpotifyClient(FakeSpotify()).user_id == "me"
