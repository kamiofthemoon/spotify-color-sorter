import pytest

from src.ui import library_view
from tests.fakes import FakeClient, run_app
from tests.test_models import make_playlist


@pytest.fixture(name="app")
def fixture_app():
    """The library with Liked Songs and a playlist of another user."""
    playlist = make_playlist(name="Not mine", owner_id="other", track_count=3)
    return run_app(library_view.render, FakeClient([playlist]))


def test_liked_songs_come_first(app):
    captions = [caption.value for caption in app.caption]
    assert captions == ["Your saved tracks", "3 tracks"]


def test_any_playlist_can_be_opened(app):
    app.button(key="open_p1").click().run()
    assert app.session_state["selected"].name == "Not mine"


def test_listen_links_to_spotify(app):
    urls = [link.url for link in app.link_button]
    assert urls == [
        "https://open.spotify.com/collection/tracks",
        "https://open.spotify.com/playlist/p1",
    ]


def test_missing_cover_gets_a_placeholder(app):
    assert len(app.get("image")) == 2


def test_playlist_without_a_name():
    app = run_app(library_view.render, FakeClient([make_playlist(name=" ")]))
    assert app.markdown[1].value == "**Untitled**"
