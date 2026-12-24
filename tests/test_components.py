from streamlit.testing.v1 import AppTest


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


def test_cover_grid_links_each_cover_to_its_track():
    app = _run("cover_grid(tracks)")
    assert not app.exception
    urls = sorted(link.url for link in app.link_button)
    assert urls == [f"https://open.spotify.com/track/t{i}" for i in range(6)]


def test_cover_grid_shown_twice_does_not_clash():
    app = _run("cover_grid(tracks)\ncover_grid(tracks)")
    assert not app.exception


def test_cover_grid_accepts_the_same_track_twice():
    app = _run("cover_grid(tracks + tracks[:1])")
    assert not app.exception
    assert len(app.link_button) == 7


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
