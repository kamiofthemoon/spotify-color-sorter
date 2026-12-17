# AppTest.from_function serializes only the function body, so every import
# must live inside the function; that trips import-outside-toplevel here.
# pylint: disable=import-outside-toplevel
from streamlit.testing.v1 import AppTest


def _script():
    import sys
    import types

    import streamlit as st

    from src.spotify.models import Playlist
    from src.ui import presets_tab
    from tests.fakes import make_result, make_tracks

    saved = st.session_state.setdefault("saved", [])
    export = types.ModuleType("src.services.export")
    export.save_as_new = lambda source, key, tracks, name: saved.append(name)
    sys.modules["src.services.export"] = export

    source = Playlist("p1", "My mix", "me", False, 6, None, "s1")
    presets_tab.render(make_result(source, make_tracks(6)))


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
    assert app.session_state["saved"] == ["My mix · Red"]
