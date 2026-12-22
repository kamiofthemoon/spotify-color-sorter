import pytest

from src.colors.conversion import hex_to_rgb, rgb_to_hex, rgb_to_hsv, rgb_to_lab


def test_hex_to_rgb():
    # test a color with #
    res = hex_to_rgb("#d43f3a")
    expected = (212, 63, 58)

    assert res == expected

    # test a color without #
    res = hex_to_rgb("D43F3A")
    expected = (212, 63, 58)

    assert res == expected


def test_hex_to_rgb_invalid():
    # check if an error appears for an invalid color
    with pytest.raises(ValueError):
        hex_to_rgb("#fff")


def test_hex_round_trip():
    # transform HEX into RGB
    rgb = hex_to_rgb("#1db954")

    # transform RGB back into HEX
    res = rgb_to_hex(rgb)
    expected = "#1db954"

    assert res == expected


def test_rgb_to_lab():
    # test black
    res = rgb_to_lab((0, 0, 0))
    expected = (0.0, 0.0, 0.0)

    assert res == pytest.approx(expected, abs=0.01)

    # test white
    res = rgb_to_lab((255, 255, 255))
    expected = (100.0, 0.0, 0.0)

    assert res == pytest.approx(expected, abs=0.01)

    # test red
    res = rgb_to_lab((255, 0, 0))
    expected = (53.24, 80.09, 67.20)

    assert res == pytest.approx(expected, abs=0.01)


def test_rgb_to_hsv():
    # test red
    res = rgb_to_hsv((255, 0, 0))
    expected = (0, 1, 1)

    assert res == pytest.approx(expected)

    # test blue
    res = rgb_to_hsv((0, 0, 255))
    expected = (240, 1, 1)

    assert res == pytest.approx(expected)

    # test gray
    res = rgb_to_hsv((128, 128, 128))
    saturation = res[1]

    assert saturation == 0
