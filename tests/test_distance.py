import pytest

from src.colors.distance import delta_e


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
    color1 = (50.0, 20.0, 30.0)
    color2 = (60.0, -10.0, 40.0)

    assert delta_e(lab1=color1, lab2=color2) == pytest.approx(
        delta_e(lab1=color2, lab2=color1)
    )


# verify if the formula CIEDE2000 is applied
def test_ciede2000_reference_pair():
    color1 = (50.0, 2.6772, -79.7751)
    color2 = (50.0, 0.0, -82.7485)

    assert delta_e(color1, color2) == pytest.approx(2.0425, abs=0.0001)


# a plain float, not numpy.float64
def test_return_type():
    color1 = (50.0, 20.0, 30.0)
    color2 = (60.0, -10.0, 40.0)

    assert isinstance(delta_e(color1, color2), float)
