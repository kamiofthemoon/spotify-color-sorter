import pytest
import requests
import spotipy

from src import main
from tests.fakes import FakeClient, find_button, run_app


@pytest.fixture(name="client", autouse=True)
def fixture_client(monkeypatch):
    """main() with a fake client and without a database."""
    client = FakeClient()
    monkeypatch.setattr(main, "get_client", lambda: client)
    monkeypatch.setattr(main, "get_connection", lambda: None)
    monkeypatch.setattr(main, "log_out", lambda conn: None)
    return client


@pytest.mark.parametrize(
    "error, message",
    [
        (spotipy.SpotifyException(429, -1, "x"), "Too many requests"),
        (spotipy.SpotifyException(500, -1, "x"), "Spotify error 500"),
        (spotipy.SpotifyOauthError("x"), "Cannot reach Spotify"),
        (requests.ConnectionError(), "Cannot reach Spotify"),
    ],
)
def test_spotify_errors_become_messages(client, monkeypatch, error, message):
    def failing_playlists():
        raise error

    monkeypatch.setattr(client, "playlists", failing_playlists)
    app = run_app(main.main)
    assert not app.exception
    assert message in app.error[0].value


def test_log_out_waits_for_a_new_login():
    app = run_app(main.main)
    find_button(app, "Log out").click().run()
    assert not app.header  # the library is hidden

    find_button(app, "Log in again").click().run()
    assert app.header[0].value == "Your library"
