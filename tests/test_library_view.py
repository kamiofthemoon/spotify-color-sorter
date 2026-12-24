# AppTest.from_function serializes only the function body, so every import
# must live inside the function; that trips import-outside-toplevel here.
# pylint: disable=import-outside-toplevel
from streamlit.testing.v1 import AppTest


def _script():
    import streamlit as st

    from src.spotify.models import Playlist
    from src.ui import library_view
    from tests.fakes import FakeClient

    client = FakeClient(
        [
            Playlist("p1", "Mine", "me", False, 3, None, "s1"),
            Playlist("p2", "Read only", "other", False, 3, None, "s2"),
            Playlist("p3", "Collab", "other", True, 3, None, "s3"),
        ]
    )
    library_view.render(client)
    st.session_state["rendered"] = True


def _run() -> AppTest:
    return AppTest.from_function(_script, default_timeout=30).run()


def test_library_renders_without_error():
    app = _run()
    assert not app.exception
    assert app.session_state["rendered"]


def test_every_playlist_can_be_opened():
    app = _run()
    # Liked Songs + 3 playlists, including ones the user cannot modify
    assert len(app.button) == 4
    assert not any(button.disabled for button in app.button)


def test_opening_a_read_only_playlist_sets_session_state():
    app = _run()
    # "Read only" belongs to someone else; opening it must still work
    app.button(key="open_p2").click().run()
    assert app.session_state["selected"].id == "p2"


def test_each_playlist_has_a_listen_link_to_spotify():
    app = _run()
    urls = [link.url for link in app.link_button]
    # Liked Songs links to the collection page, real playlists to their id
    assert "open.spotify.com/collection/tracks" in urls[0]
    assert "open.spotify.com/playlist/p1" in urls[1]


def test_cards_show_the_track_count():
    app = _run()
    captions = [c.value for c in app.caption]
    assert "Your saved tracks" in captions  # Liked Songs
    assert "3 tracks" in captions  # a real playlist


def test_liked_songs_without_a_cover_shows_a_placeholder():
    app = _run()
    # Liked Songs has no image_url, so it falls back to the 💚 placeholder
    assert any("💚" in md.value for md in app.markdown)
