from src.ui.components import cover_grid, cover_strip, save_form
from tests.fakes import FakeExporter, find_button, make_result, make_tracks, run_app


def test_cover_grid_links_each_cover_to_its_track():
    app = run_app(cover_grid, make_tracks(3))
    urls = [link.url for link in app.link_button]
    assert urls == [f"https://open.spotify.com/track/t{i}" for i in range(3)]


def test_cover_grid_accepts_the_same_track_twice():
    app = run_app(cover_grid, make_tracks(1) * 2)
    assert not app.exception
    assert len(app.link_button) == 2


def test_cover_strip_shows_every_cover():
    app = run_app(cover_strip, make_tracks(3))
    assert len(app.get("image")) == 3


def test_save_form_saves_with_the_chosen_name():
    exporter = FakeExporter()
    app = run_app(save_form, make_result(), exporter, "gradient", [])
    assert app.text_input[0].value == "My mix · gradient"

    app.text_input[0].set_value("Rainbow").run()
    find_button(app, "Save").click().run()

    assert exporter.saved == [("gradient", "Rainbow")]


def test_save_form_needs_a_name():
    app = run_app(save_form, make_result(), FakeExporter(), "gradient", [])
    app.text_input[0].set_value(" ").run()
    assert find_button(app, "Save").disabled
