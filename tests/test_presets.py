import pytest

from src.colors.extraction import Palette, PaletteColor
from src.colors.presets import (
    PRESETS,
    _color_weight,
    classify_color,
    classify_palette,
)

COLOR_CASES = [
    # Red, including a dark red (not brown) and a hue near 360
    ((255, 0, 0), "Red"),
    ((220, 30, 30), "Red"),
    ((200, 20, 60), "Red"),
    ((139, 0, 0), "Red"),
    # Orange
    ((255, 140, 0), "Orange"),
    ((230, 120, 40), "Orange"),
    # Yellow
    ((255, 255, 0), "Yellow"),
    ((240, 200, 40), "Yellow"),
    # Green
    ((0, 200, 0), "Green"),
    ((34, 139, 34), "Green"),
    ((150, 200, 50), "Green"),
    # Blue
    ((0, 0, 255), "Blue"),
    ((0, 0, 128), "Blue"),
    ((70, 130, 180), "Blue"),
    ((0, 191, 255), "Blue"),
    # Purple
    ((148, 0, 211), "Purple"),
    ((120, 80, 200), "Purple"),
    # Pink, including pale light reds
    ((255, 105, 180), "Pink"),
    ((255, 182, 193), "Pink"),
    ((240, 150, 160), "Pink"),
    # Brown (dark orange)
    ((139, 69, 19), "Brown"),
    ((101, 67, 33), "Brown"),
    ((150, 90, 50), "Brown"),
    # Black, including a very dark red
    ((0, 0, 0), "Black"),
    ((20, 20, 20), "Black"),
    ((40, 5, 5), "Black"),
    # White
    ((255, 255, 255), "White"),
    ((245, 245, 240), "White"),
    # Gray
    ((128, 128, 128), "Gray"),
    ((80, 80, 80), "Gray"),
    ((180, 180, 185), "Gray"),
]


@pytest.mark.parametrize("rgb, expected", COLOR_CASES)
def test_classify_color(rgb, expected):
    result = classify_color(rgb)

    assert result == expected
    assert result in PRESETS


def _make_color(rgb, share):
    """PaletteColor for tests; lab is not used by the presets."""
    return PaletteColor(rgb=rgb, lab=(0, 0, 0), share=share)


# every preset covering at least 25% is kept, largest first
def test_classify_palette_two_presets_above_threshold():
    palette = Palette(
        colors=(
            _make_color((255, 255, 255), 0.66),
            _make_color((255, 0, 0), 0.34),
        )
    )

    assert classify_palette(palette) == ["White", "Red"]


# two reds of 15% each make 30% red
def test_classify_palette_combines_shares():
    palette = Palette(
        colors=(
            _make_color((255, 255, 255), 0.70),
            _make_color((255, 0, 0), 0.15),
            _make_color((139, 0, 0), 0.15),
        )
    )

    assert classify_palette(palette) == ["White", "Red"]


# no preset reaches 25%: the dominant color decides
def test_classify_palette_fallback_to_dominant():
    palette = Palette(
        colors=(
            _make_color((255, 0, 0), 0.20),
            _make_color((0, 0, 255), 0.20),
            _make_color((0, 255, 0), 0.20),
            _make_color((255, 255, 0), 0.20),
            _make_color((255, 255, 255), 0.20),
        )
    )

    assert classify_palette(palette) == ["Red"]


# a black cover with a blue logo is both black and blue
def test_classify_palette_adds_accent():
    palette = Palette(
        colors=(
            _make_color((0, 0, 0), 0.90),
            _make_color((0, 0, 255), 0.10),
        ),
        accent=_make_color((0, 0, 255), 0.10),
    )

    assert classify_palette(palette) == ["Black", "Blue"]


# the accent is added even when the dominant color decides
def test_classify_palette_fallback_keeps_accent():
    palette = Palette(
        colors=(
            _make_color((255, 0, 0), 0.20),
            _make_color((0, 255, 0), 0.20),
            _make_color((255, 255, 0), 0.20),
            _make_color((255, 255, 255), 0.20),
            _make_color((0, 0, 255), 0.20),
        ),
        accent=_make_color((0, 0, 255), 0.20),
    )

    assert classify_palette(palette) == ["Red", "Blue"]


# an accent already in the list is not added twice
def test_classify_palette_does_not_duplicate_accent():
    palette = Palette(
        colors=(
            _make_color((255, 0, 0), 0.60),
            _make_color((0, 0, 255), 0.40),
        ),
        accent=_make_color((255, 0, 0), 0.60),
    )

    assert classify_palette(palette) == ["Red", "Blue"]


# white 85% with a red band of 15%: the default ignores red, weighting keeps it
def test_weighting_off_by_default():
    palette = Palette(
        colors=(
            _make_color((255, 255, 255), 0.85),
            _make_color((220, 30, 30), 0.15),
        )
    )

    assert classify_palette(palette) == ["White"]
    assert classify_palette(palette, weight_by_saturation=True) == ["White", "Red"]


# a vivid color moves ahead of a larger neutral one
def test_weighting_puts_vivid_colors_first():
    palette = Palette(
        colors=(
            _make_color((255, 255, 255), 0.66),
            _make_color((220, 30, 30), 0.34),
        )
    )

    assert classify_palette(palette) == ["White", "Red"]
    assert classify_palette(palette, weight_by_saturation=True) == ["Red", "White"]


# a small blue logo on black reaches the threshold once weighted
def test_weighting_small_logo_on_black():
    palette = Palette(
        colors=(
            _make_color((0, 0, 0), 0.90),
            _make_color((30, 60, 220), 0.10),
        )
    )

    assert "Blue" in classify_palette(palette, weight_by_saturation=True)


# an all-white cover stays white (and does not divide by zero)
def test_weighting_neutral_cover():
    palette = Palette(colors=(_make_color((255, 255, 255), 1.0),))

    assert classify_palette(palette, weight_by_saturation=True) == ["White"]


# a near-black red counts less than a vivid red, although both are saturated
def test_color_weight_near_black():
    assert _color_weight((40, 5, 5)) < _color_weight((220, 30, 30))
    assert _color_weight((255, 255, 255)) == 0.2
