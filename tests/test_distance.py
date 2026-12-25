import pytest

from src.colors.distance import delta_e, palette_distance, SHARE_PENALTY
from src.colors.extraction import Palette, PaletteColor


def make_palette():
    """Create a test palette."""
    c1 = PaletteColor(rgb=(255, 0, 0), lab=(53.2, 80.1, 67.2), share=0.6)

    c2 = PaletteColor(rgb=(0, 0, 255), lab=(32.3, 79.2, -107.8), share=0.4)

    return Palette(colors=(c1, c2))


# a color is at distance 0 from itself
def test_same_color():
    color = (50.0, 20.0, 30.0)

    assert delta_e(color, color) == pytest.approx(0.0)


# black and white are 100 apart
def test_black_and_white():
    black = (0.0, 0.0, 0.0)
    white = (100.0, 0.0, 0.0)

    assert delta_e(black, white) == pytest.approx(100.0)


# the order of the arguments does not matter
def test_symmetry():
    c1 = (50.0, 20.0, 30.0)
    c2 = (60.0, -10.0, 40.0)

    assert delta_e(lab1=c1, lab2=c2) == pytest.approx(delta_e(lab1=c2, lab2=c1))


# check that the CIEDE2000 formula is applied
def test_ciede2000_reference_pair():
    c1 = (50.0, 2.6772, -79.7751)
    c2 = (50.0, 0.0, -82.7485)

    assert delta_e(c1, c2) == pytest.approx(2.0425, abs=0.0001)


# a plain float, not numpy.float64
def test_return_type():
    c1 = (50.0, 20.0, 30.0)
    c2 = (60.0, -10.0, 40.0)

    assert isinstance(delta_e(c1, c2), float)


# exact match: only the share penalty remains
def test_palette_distance_exact_color():
    palette = make_palette()
    wanted_lab = (53.2, 80.1, 67.2)

    res = palette_distance(palette, wanted_lab)

    expected = SHARE_PENALTY * (1 - 0.6)

    assert res == pytest.approx(expected)


# a non-dominant color can still be the closest one
def test_palette_uses_closest_color():
    palette = make_palette()
    wanted_lab = (32.3, 79.2, -107.8)

    res = palette_distance(palette, wanted_lab)

    expected = SHARE_PENALTY * (1 - 0.4)

    assert res == pytest.approx(expected)


# same color twice: the larger share gives the smaller distance
def test_palette_distance_prefers_larger_share():
    c1 = PaletteColor(rgb=(255, 0, 0), lab=(50.0, 70.0, 50.0), share=0.8)
    c2 = PaletteColor(rgb=(0, 0, 255), lab=(50.0, 70.0, 50.0), share=0.2)

    palette = Palette(colors=(c1, c2))
    wanted_lab = (50.0, 70.0, 50.0)

    res = palette_distance(palette, wanted_lab)

    expected = SHARE_PENALTY * (1 - 0.8)

    assert res == pytest.approx(expected)


# a mostly red cover is closer to red than a white cover with a red detail
def test_palette_distance_mostly_red_beats_red_detail():
    red = (53.2, 80.1, 67.2)
    white = (100.0, 0.0, 0.0)
    mostly_red = Palette(
        colors=(
            PaletteColor(rgb=(255, 0, 0), lab=red, share=0.9),
            PaletteColor(rgb=(255, 255, 255), lab=white, share=0.1),
        )
    )
    red_detail = Palette(
        colors=(
            PaletteColor(rgb=(255, 255, 255), lab=white, share=0.9),
            PaletteColor(rgb=(255, 0, 0), lab=red, share=0.1),
        )
    )

    assert palette_distance(mostly_red, red) < palette_distance(red_detail, red)
