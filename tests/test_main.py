from unittest.mock import patch

import pytest
import requests
import spotipy
from streamlit.testing.v1 import AppTest

from tests.fakes import FakeClient


@pytest.fixture(name="playlists")
def _playlists():
    """Run main() with a fake client; the test chooses what playlists() does."""
    with (
        patch("src.main.get_client", return_value=FakeClient()),
        patch("src.main.get_connection"),
        patch("src.main.log_out"),
        patch.object(FakeClient, "playlists", return_value=[]) as playlists,
    ):
        yield playlists


def _run() -> AppTest:
    script = "from src.main import main\nmain()"
    return AppTest.from_string(script, default_timeout=30).run()


@pytest.mark.parametrize(
    "error, message",
    [
        (spotipy.SpotifyException(429, -1, "x"), "Too many requests"),
        (spotipy.SpotifyException(500, -1, "x"), "Spotify error 500"),
        (requests.ConnectionError(), "Check your connection"),
    ],
)
def test_spotify_errors_become_messages(playlists, error, message):
    playlists.side_effect = error
    app = _run()
    assert not app.exception
    assert message in app.error[0].value


def test_log_out_waits_for_a_new_login(playlists):
    app = _run()
    app.button[0].click().run()  # Log out
    assert app.success[0].value == "You are logged out."
    assert playlists.call_count == 1  # Spotify is not called again
    app.button[1].click().run()  # Log in again
    assert playlists.call_count == 2
