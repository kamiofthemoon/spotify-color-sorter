# AppTest.from_function serializes only the function body, so every import
# must live inside the function; that trips import-outside-toplevel here.
# pylint: disable=import-outside-toplevel
from streamlit.testing.v1 import AppTest


def _script():
    import streamlit as st

    from src.ui import gradient_tab
    from tests.fakes import make_playlist, make_result, make_tracks

    exporter = st.session_state["exporter"]
    result = make_result(make_playlist(), make_tracks(6))
    gradient_tab.render(result, exporter, True)


def _run(exporter) -> AppTest:
    app = AppTest.from_function(_script, default_timeout=30)
    app.session_state["exporter"] = exporter
    return app.run()


def _reorder_button(app):
    return [b for b in app.button if b.label == "Reorder original playlist"][0]


def test_reorder_button_disabled_until_confirmed():
    from tests.fakes import FakeExporter

    app = _run(FakeExporter())
    app.radio[1].set_value("Reorder original").run()  # "Save as" -> reorder
    assert _reorder_button(app).disabled


def test_reorder_happens_after_confirmation():
    from tests.fakes import FakeExporter

    exporter = FakeExporter()
    app = _run(exporter)
    app.radio[1].set_value("Reorder original").run()
    app.checkbox[0].check().run()  # confirm
    _reorder_button(app).click().run()
    assert not app.exception
    assert len(exporter.reordered) == 1


def test_a_changed_playlist_shows_a_message_not_a_crash():
    from tests.fakes import FakeExporter

    exporter = FakeExporter(reorder_error="The playlist changed since it was loaded")
    app = _run(exporter)
    app.radio[1].set_value("Reorder original").run()
    app.checkbox[0].check().run()
    _reorder_button(app).click().run()
    assert not app.exception
    assert "changed" in app.error[0].value
