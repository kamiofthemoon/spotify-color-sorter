import pytest

from src.ui import presets_tab
from tests.fakes import find_button, make_result, run_app


@pytest.fixture(name="app")
def fixture_app(exporter):
    """The tab before any color is chosen."""
    return run_app(presets_tab.render, make_result(), exporter)


def test_empty_presets_are_hidden(app):
    labels = [checkbox.label for checkbox in app.checkbox]
    assert labels == ["🔴 Red · 3", "🔵 Blue · 2", "🌸 Pink · 1"]


def test_nothing_to_create_before_choosing(app):
    assert find_button(app, "Create playlists").disabled
    assert not app.subheader


def test_chosen_presets_are_previewed(app):
    app.checkbox[0].check().run()
    assert app.subheader[0].value == "🔴 Red · 3"
    assert len(app.get("image")) == 3


def test_each_chosen_preset_becomes_a_playlist(app, exporter):
    app.checkbox[0].check().run()
    app.checkbox[1].check().run()
    find_button(app, "Create playlists").click().run()
    assert exporter.saved == [("Red", "My mix · Red"), ("Blue", "My mix · Blue")]
