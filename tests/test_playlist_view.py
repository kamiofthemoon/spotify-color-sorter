# AppTest.from_function serializes only the function body, so every import
# must live inside the function; that trips import-outside-toplevel here.
# pylint: disable=import-outside-toplevel
from streamlit.testing.v1 import AppTest


def _with_analysis():
    import sys
    import types

    import streamlit as st

    from src.spotify.models import Playlist
    from src.ui import playlist_view
    from tests.fakes import FakeClient, make_result, make_tracks

    source = Playlist("p1", "My mix", "me", False, 6, None, "s1")
    result = make_result(source, make_tracks(6))

    analysis = types.ModuleType("src.services.analysis")
    analysis.analyze = lambda client, playlist, on_progress=None: result
    sys.modules["src.services.analysis"] = analysis

    playlist_view.render(FakeClient(), source)
    st.session_state["seen_tabs"] = len(st.tabs(["x"]))  # noqa: F841


def _without_analysis():
    import sys

    from src.spotify.models import Playlist
    from src.ui import playlist_view
    from tests.fakes import FakeClient

    sys.modules.pop("src.services.analysis", None)
    source = Playlist("p1", "My mix", "me", False, 6, None, "s1")
    playlist_view.render(FakeClient(), source)


def test_playlist_view_shows_four_tabs():
    app = AppTest.from_function(_with_analysis, default_timeout=30).run()
    assert not app.exception
    labels = [tab.label for tab in app.tabs]
    assert labels[:4] == ["Overview", "Presets", "Color picker", "Gradient"]


def test_playlist_view_without_service_shows_a_message():
    app = AppTest.from_function(_without_analysis, default_timeout=30).run()
    assert not app.exception
    texts = [info.value for info in app.info]
    assert any("not implemented yet" in text for text in texts)
