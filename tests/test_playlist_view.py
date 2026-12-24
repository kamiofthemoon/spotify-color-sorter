import pytest

from src.ui import playlist_view
from tests.fakes import FakeClient, find_button, make_result, run_app


@pytest.fixture(name="analyzed")
def fixture_analyzed(monkeypatch):
    """Playlists analyzed so far; the analysis itself is fake."""
    analyzed = []

    def fake_analyze(_client, playlist, _conn, _on_progress):
        analyzed.append(playlist)
        return make_result()

    monkeypatch.setattr(playlist_view, "analyze", fake_analyze)
    return analyzed


@pytest.fixture(name="app")
def fixture_app(analyzed):  # pylint: disable=unused-argument
    """An open playlist."""
    return run_app(playlist_view.render, FakeClient(), make_result().source, None)


def test_playlist_view_shows_four_tabs(app):
    assert not app.exception
    labels = [tab.label for tab in app.tabs]
    assert labels == ["Overview", "Presets", "Color picker", "Gradient"]


def test_playlist_is_analyzed_only_once(app, analyzed):
    app.checkbox[0].check().run()
    assert analyzed == [make_result().source]


def test_back_to_library_clears_the_selection(app):
    find_button(app, "← Back to library").click().run()
    assert app.session_state["selected"] is None
