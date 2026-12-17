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


def test_read_only_playlist_button_is_disabled():
    app = _run()
    # buttons: Liked Songs, Mine, Read only, Collab -> only "Read only" disabled
    assert [button.disabled for button in app.button] == [False, False, True, False]


def test_opening_a_playlist_sets_session_state():
    app = _run()
    app.button[1].click().run()  # "Mine"
    assert app.session_state["selected"].id == "p1"
