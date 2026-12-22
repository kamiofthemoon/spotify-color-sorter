import json
import warnings
from dataclasses import FrozenInstanceError

import pytest
from PIL import Image, ImageDraw

from src.colors import extraction
from src.colors.extraction import (
    PaletteColor,
    Palette,
    extract_palette,
    extract_palette_colorthief,
)


def make_palette():
    """Create a test palette."""
    c1 = PaletteColor(rgb=(255, 0, 0), lab=(53.2, 80.1, 67.2), share=0.6)

    c2 = PaletteColor(rgb=(0, 0, 255), lab=(32.3, 79.2, -107.8), share=0.4)

    accent = PaletteColor(rgb=(255, 0, 0), lab=(53.2, 80.1, 67.2), share=0.6)

    return Palette(colors=(c1, c2), accent=accent)


def test_dominant():
    palette = make_palette()

    assert palette.dominant == palette.colors[0]


def test_json_round_trip():
    palette = make_palette()

    restored_palette = Palette.from_dict(json.loads(json.dumps(palette.to_dict())))

    assert restored_palette == palette


def test_json_round_trip_without_accent():
    palette = make_palette()

    palette = Palette(colors=palette.colors, accent=None)

    restored_palette = Palette.from_dict(json.loads(json.dumps(palette.to_dict())))

    assert restored_palette == palette
    assert restored_palette.accent is None


def test_immutability():
    palette = make_palette()

    with pytest.raises(FrozenInstanceError):
        palette.accent = None


WHITE = (255, 255, 255)
RED = (220, 30, 30)


def _two_color_image():
    """White cover with a red band on its left third."""
    image = Image.new("RGB", (300, 300), WHITE)
    ImageDraw.Draw(image).rectangle([0, 0, 99, 299], fill=RED)
    return image


# one color only: one palette color covering everything
def test_single_color_image():
    palette = extract_palette(Image.new("RGB", (300, 300), (0, 0, 255)))

    assert len(palette.colors) == 1
    assert palette.dominant.rgb == (0, 0, 255)
    assert palette.dominant.share == pytest.approx(1.0)


# white covers 2/3, so it is the dominant color
def test_dominant_is_largest_area():
    palette = extract_palette(_two_color_image())

    assert palette.dominant.rgb == WHITE
    assert palette.dominant.share == pytest.approx(2 / 3, abs=0.05)


# the red band is found as the second color
def test_finds_second_color():
    palette = extract_palette(_two_color_image())

    assert palette.colors[1].rgb == pytest.approx(RED, abs=10)


# the shares cover the whole image
def test_shares_sum_to_one():
    palette = extract_palette(_two_color_image())

    assert sum(color.share for color in palette.colors) == pytest.approx(1.0)


# colors are sorted by share, largest first
def test_sorted_by_share():
    shares = [color.share for color in extract_palette(_two_color_image()).colors]

    assert shares == sorted(shares, reverse=True)


# never more than k colors
def test_at_most_k_colors():
    assert len(extract_palette(_two_color_image(), k=2).colors) <= 2


# the same cover always gives the same palette (fixed seed)
def test_reproducible():
    assert extract_palette(_two_color_image()) == extract_palette(_two_color_image())


# grayscale and transparent covers are converted to RGB first
@pytest.mark.parametrize("mode, color", [("L", 128), ("RGBA", (0, 128, 0, 255))])
def test_other_image_modes(mode, color):
    palette = extract_palette(Image.new(mode, (300, 300), color))

    assert len(palette.colors) == 1


# plain Python numbers, so the palette can be saved as JSON
def test_plain_python_types():
    color = extract_palette(_two_color_image()).dominant

    assert all(isinstance(value, int) for value in color.rgb)
    assert all(isinstance(value, float) for value in color.lab)
    assert isinstance(color.share, float)


# k-means must not warn on a cover with fewer colors than k
def test_no_warning_for_few_colors():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        extract_palette(Image.new("RGB", (300, 300), (0, 0, 255)))


BLACK = (0, 0, 0)


def _cover(background, fill=None, box=None):
    """300x300 cover, optionally with a filled rectangle (left, top, right, bottom)."""
    image = Image.new("RGB", (300, 300), background)
    if fill is not None:
        ImageDraw.Draw(image).rectangle(box, fill=fill)
    return image


# a red band on white: white is the dominant color, red the accent
def test_accent_on_white_background():
    palette = extract_palette(_two_color_image())

    assert palette.dominant.rgb == WHITE
    assert palette.accent.rgb == pytest.approx(RED, abs=10)


# a small blue logo on black: black is the dominant color, blue the accent
def test_accent_on_black_background():
    blue = (30, 60, 220)
    palette = extract_palette(_cover(BLACK, blue, [100, 100, 199, 189]))

    assert palette.dominant.rgb == BLACK
    assert palette.accent.rgb == pytest.approx(blue, abs=10)


# the accent is always one of the palette colors
def test_accent_is_a_palette_color():
    palette = extract_palette(_two_color_image())

    assert palette.accent in palette.colors


# a red spot under 5% of the cover is too small to be the accent
def test_no_accent_for_tiny_spot():
    palette = extract_palette(_cover(WHITE, RED, [0, 0, 39, 39]))

    assert palette.accent is None


# a gray cover has no saturated color
def test_no_accent_for_gray_cover():
    palette = extract_palette(_cover((128, 128, 128)))

    assert palette.accent is None


# a very dark red looks black, so it cannot be the accent
def test_no_accent_for_near_black_color():
    palette = extract_palette(_cover(BLACK, (40, 5, 5), [0, 0, 149, 299]))

    assert palette.accent is None


BLUE = (0, 0, 255)
YELLOW = (240, 200, 40)


def _blue_yellow_image():
    """Blue cover, yellow band on the left third; no white, colorthief skips it."""
    image = Image.new("RGB", (300, 300), BLUE)
    ImageDraw.Draw(image).rectangle([0, 0, 99, 299], fill=YELLOW)
    return image


# blue covers 2/3 of the cover, so it is the dominant color
def test_colorthief_dominant_color():
    palette = extract_palette_colorthief(_blue_yellow_image())

    assert palette.dominant.rgb == pytest.approx(BLUE, abs=15)
    assert palette.dominant.share == pytest.approx(2 / 3, abs=0.05)


# the yellow band is found as the second color
def test_colorthief_second_color():
    palette = extract_palette_colorthief(_blue_yellow_image())

    assert palette.colors[1].rgb == pytest.approx(YELLOW, abs=15)


# every pixel belongs to exactly one palette color
def test_colorthief_shares_sum_to_one():
    palette = extract_palette_colorthief(_blue_yellow_image())

    assert sum(color.share for color in palette.colors) == pytest.approx(1.0)


# colors are sorted by share, largest first
def test_colorthief_sorted_by_share():
    shares = [c.share for c in extract_palette_colorthief(_blue_yellow_image()).colors]

    assert shares == sorted(shares, reverse=True)


# never more than k colors, and none without pixels
def test_colorthief_at_most_k_colors_without_empty_ones():
    palette = extract_palette_colorthief(_blue_yellow_image(), k=5)

    assert len(palette.colors) <= 5
    assert all(color.share > 0 for color in palette.colors)


# plain Python numbers, so the palette can be saved as JSON
def test_colorthief_plain_python_types():
    color = extract_palette_colorthief(_blue_yellow_image()).dominant

    assert all(isinstance(value, int) for value in color.rgb)
    assert isinstance(color.share, float)


class _PaddingColorThief:  # pylint: disable=too-few-public-methods
    """Stands in for ColorThief and returns the padded palette seen in practice."""

    def __init__(self, _file):
        pass

    def get_palette(self, color_count, quality):  # pylint: disable=unused-argument
        """2 real colors, then a made-up one repeated, with an invalid 256."""
        return [(4, 4, 252), (244, 204, 44), (64, 104, 256), (64, 104, 256)]


# padding colors are cleaned: no duplicates, no value above 255
def test_colorthief_cleans_padding(monkeypatch):
    monkeypatch.setattr(extraction, "ColorThief", _PaddingColorThief)

    palette = extract_palette_colorthief(_blue_yellow_image())
    rgbs = [color.rgb for color in palette.colors]

    assert len(rgbs) == len(set(rgbs))
    assert all(0 <= value <= 255 for rgb in rgbs for value in rgb)
    assert rgbs[:2] == [(4, 4, 252), (244, 204, 44)]
    assert all(color.share < 0.05 for color in palette.colors[2:])


# an all-white cover would make colorthief fail; it gives one white color instead
def test_colorthief_white_cover():
    palette = extract_palette_colorthief(Image.new("RGB", (300, 300), "white"))

    assert len(palette.colors) == 1
    assert palette.dominant.rgb == (255, 255, 255)
    assert palette.dominant.share == pytest.approx(1.0)
    assert palette.accent is None
