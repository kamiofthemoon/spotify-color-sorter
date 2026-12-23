# AppTest.from_function serializes only the function body, so every import
# must live inside the function; that trips import-outside-toplevel here.
# pylint: disable=import-outside-toplevel
from unittest.mock import patch

import pytest
from streamlit.testing.v1 import AppTest

from tests import fakes


def _script():
    import streamlit as st

    from src.ui import playlist_view
    from tests.fakes import FakeClient, make_playlist

    # like main.py: after "Back", the playlist is no longer shown
    if st.session_state.get("selected", "open") is not None:
        playlist_view.render(FakeClient(), make_playlist(), "conn")


@pytest.fixture(name="analyze")
def _analyze():
    # autospec: a call with the wrong arguments fails, like the real function
    with patch("src.ui.playlist_view.analyze", autospec=True) as fake:
        fake.return_value = fakes.make_result(
            fakes.make_playlist(), fakes.make_tracks(6)
        )
        yield fake


def _run() -> AppTest:
    return AppTest.from_function(_script, default_timeout=30).run()


def test_playlist_view_shows_four_tabs(analyze):
    app = _run()
    assert not app.exception
    labels = [tab.label for tab in app.tabs]
    assert labels == ["Overview", "Presets", "Color picker", "Gradient"]
    # the playlist and the database reach the service
    assert analyze.call_args.args[1:3] == (fakes.make_playlist(), "conn")


def test_analysis_runs_once_across_reruns(analyze):
    app = _run()
    app.checkbox[0].check().run()
    app.checkbox[1].check().run()
    assert not app.exception
    assert analyze.call_count == 1


def test_back_button_clears_the_selection_and_the_result(analyze):
    app = _run()
    app.button[0].click().run()
    assert not app.exception
    assert app.session_state["selected"] is None
    assert app.session_state["result"] is None
    assert analyze.call_count == 1
