from streamlit.testing.v1 import AppTest

from tests.fakes import make_tracks


def _run(body: str) -> AppTest:
    """Run a small script that uses the components and return the app."""
    header = (
        "import streamlit as st\n"
        "from src.ui.components import cover_grid, cover_strip, save_form\n"
        "from tests.fakes import make_tracks\n"
        "tracks = make_tracks(6)\n"
    )
    app = AppTest.from_string(header + body, default_timeout=30).run()
    return app


def test_cover_grid_renders_one_button_per_track():
    app = _run("cover_grid(tracks, key_prefix='a')")
    assert not app.exception
    assert len(app.button) == len(make_tracks(6))


def test_cover_grid_returns_clicked_track():
    app = _run("st.session_state['clicked'] = cover_grid(tracks, key_prefix='a')")
    app.button[0].click().run()
    assert not app.exception
    assert app.session_state["clicked"].id == "t0"


def test_cover_grid_prefix_keeps_keys_unique():
    app = _run("cover_grid(tracks, key_prefix='a')\ncover_grid(tracks, key_prefix='b')")
    assert not app.exception  # same tracks twice would clash without the prefix


def test_save_form_disables_save_when_name_is_empty():
    app = _run("st.session_state['out'] = save_form('')")
    assert not app.exception
    assert app.button[0].disabled


def test_save_form_returns_name_and_confirmation():
    app = _run("st.session_state['out'] = save_form('My mix')")
    assert app.session_state["out"] == ("My mix", False)


def test_cover_strip_runs_without_tracks():
    app = _run("cover_strip([])")
    assert not app.exception
