from src.spotify.models import LIKED_SONGS_ID
from src.ui import gradient_tab
from tests.fakes import FakeExporter, find_button, make_result, run_app
from tests.test_models import make_playlist


def _open_reorder(exporter):
    """The tab with "Reorder original" chosen."""
    app = run_app(gradient_tab.render, make_result(), exporter, True)
    return app.radio[1].set_value("Reorder original").run()


def test_gradient_is_saved_as_a_new_playlist(exporter):
    app = run_app(gradient_tab.render, make_result(), exporter, True)
    find_button(app, "Save").click().run()
    assert exporter.saved == [("gradient", "My mix · gradient")]


def test_reorder_needs_confirmation(exporter):
    app = _open_reorder(exporter)
    assert find_button(app, "Reorder original playlist").disabled


def test_reorder_and_undo(exporter):
    app = _open_reorder(exporter)
    app.checkbox[0].check().run()

    find_button(app, "Reorder original playlist").click().run()
    assert exporter.reordered

    find_button(app, "Undo reorder").click().run()
    assert not exporter.reordered


def test_changed_playlist_shows_a_message():
    app = _open_reorder(FakeExporter(error="The playlist changed"))
    app.checkbox[0].check().run()
    find_button(app, "Reorder original playlist").click().run()
    assert app.error[0].value == "The playlist changed"


def test_read_only_playlist_cannot_be_reordered(exporter):
    app = run_app(gradient_tab.render, make_result(), exporter, False)
    assert len(app.radio) == 1  # only the method


def test_liked_songs_cannot_be_reordered(exporter):
    result = make_result(source=make_playlist(id=LIKED_SONGS_ID))
    app = run_app(gradient_tab.render, result, exporter, True)
    assert len(app.radio) == 1
