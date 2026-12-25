import pytest

from src.colors.conversion import rgb_to_lab
from src.colors.extraction import Palette, PaletteColor
from src.ui import picker_tab
from tests.fakes import find_button, make_result, run_app


@pytest.fixture(name="app")
def fixture_app(exporter):
    """The tab for a playlist where only the first cover is red."""
    red = PaletteColor(rgb=(255, 0, 0), lab=rgb_to_lab((255, 0, 0)), share=1.0)
    result = make_result(palettes={"a0": Palette(colors=(red,))})
    return run_app(picker_tab.render, result, exporter)


def test_picker_shows_the_close_covers(app):
    app.color_picker[0].set_value("#ff0000").run()
    assert app.caption[0].value == "1 track(s) within tolerance."


def test_picker_saves_the_close_covers(app, exporter):
    app.color_picker[0].set_value("#ff0000").run()
    find_button(app, "Save").click().run()
    assert exporter.saved == [("#ff0000", "My mix · #ff0000")]


def test_picker_takes_a_color_from_a_cover(app):
    # 1. open the cover grid, 2. pick the only cover, 3. click its red swatch
    next(b for b in app.button if "Pick a cover" in b.label).click().run()
    find_button(app, "Pick").click().run()
    find_button(app, "#ff0000").click().run()
    assert app.color_picker[0].value == "#ff0000"


def test_nothing_to_save_without_matches(app):
    app.color_picker[0].set_value("#0000ff").run()
    save_buttons = [b for b in app.button if b.label == "Save"]
    assert not save_buttons
