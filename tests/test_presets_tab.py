# AppTest.from_function serializes only the function body, so every import
# must live inside the function; that trips import-outside-toplevel here.
# pylint: disable=import-outside-toplevel
from streamlit.testing.v1 import AppTest


def _script():
    import streamlit as st

    from src.ui import presets_tab
    from tests.fakes import FakeExporter, make_playlist, make_result, make_tracks

    exporter = st.session_state.setdefault("exporter", FakeExporter())
    result = make_result(make_playlist(), make_tracks(6))
    presets_tab.render(result, exporter, True)


def _run() -> AppTest:
    return AppTest.from_function(_script, default_timeout=30).run()


def test_presets_hides_empty_presets():
    app = _run()
    assert not app.exception
    # preset_counts has Red, Blue, Pink (>0) and Green (0) -> 3 checkboxes
    assert len(app.checkbox) == 3


def test_create_button_disabled_until_a_color_is_chosen():
    app = _run()
    create = [b for b in app.button if b.label == "Create playlists"][0]
    assert create.disabled


def test_choosing_a_preset_creates_a_playlist():
    app = _run()
    app.checkbox[0].check().run()  # Red
    create = [b for b in app.button if b.label == "Create playlists"][0]
    create.click().run()
    assert app.session_state["exporter"].saved == [("Red", "My mix · Red")]


def test_no_preview_before_a_color_is_chosen():
    app = _run()
    assert not app.subheader


def test_checking_a_preset_previews_its_covers():
    app = _run()
    app.checkbox[0].check().run()  # Red -> 3 tracks in make_result
    assert not app.exception
    assert app.subheader[0].value == "🔴 Red · 3"
