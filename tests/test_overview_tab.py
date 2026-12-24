# AppTest.from_function serializes only the function body, so every import
# must live inside the function; that trips import-outside-toplevel here.
# pylint: disable=import-outside-toplevel
from streamlit.testing.v1 import AppTest


def _script():
    from src.ui import overview_tab
    from tests.fakes import FakeExporter, make_playlist, make_result, make_tracks

    result = make_result(make_playlist(), make_tracks(6))
    overview_tab.render(result, FakeExporter(), True)


def _run() -> AppTest:
    return AppTest.from_function(_script, default_timeout=30).run()


def test_overview_renders_without_error():
    app = _run()
    assert not app.exception


def test_overview_shows_the_three_sections():
    app = _run()
    headers = [sub.value for sub in app.subheader]
    assert headers == ["Covers", "Tracks per preset", "Color wheel"]


def test_overview_links_each_cover_to_its_album():
    app = _run()
    assert len(app.link_button) == 6
