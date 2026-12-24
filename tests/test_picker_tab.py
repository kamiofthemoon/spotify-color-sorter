# AppTest.from_function serializes only the function body, so every import
# must live inside the function; that trips import-outside-toplevel here.
# pylint: disable=import-outside-toplevel
from streamlit.testing.v1 import AppTest


def _script():
    import streamlit as st

    from src.colors.conversion import rgb_to_lab
    from src.colors.extraction import Palette, PaletteColor
    from src.ui import picker_tab
    from tests.fakes import FakeExporter, make_playlist, make_result, make_tracks

    result = make_result(make_playlist(), make_tracks(2))
    red = PaletteColor((255, 0, 0), rgb_to_lab((255, 0, 0)), 1.0)
    result.palettes["a0"] = Palette((red,), red)  # only the first cover is red
    exporter = st.session_state.setdefault("exporter", FakeExporter())
    picker_tab.render(result, exporter, True)


def _run(color: str) -> AppTest:
    app = AppTest.from_function(_script, default_timeout=30).run()
    return app.color_picker[0].set_value(color).run()


def test_picker_shows_and_saves_the_close_covers():
    app = _run("#ff0000")
    assert app.caption[0].value == "1 track(s) within tolerance."
    app.button[0].click().run()  # Save
    assert not app.exception
    assert app.session_state["exporter"].saved == [("#ff0000", "My mix · #ff0000")]


def test_nothing_to_save_without_matches():
    app = _run("#0000ff")
    assert not app.button
