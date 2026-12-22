"""Conversions between HEX, RGB, CIELAB and HSV."""

import colorsys

import numpy as np
from skimage.color import rgb2lab  # pylint: disable=no-name-in-module

RGB = tuple[int, int, int]
LAB = tuple[float, float, float]


def hex_to_rgb(value: str) -> RGB:
    """'#d43f3a' -> (212, 63, 58)."""
    value = value.lstrip("#")
    if len(value) != 6:
        raise ValueError(f"Invalid HEX color: {value}")
    # transform each pair of hex digits to an int (base 16)
    red = value[0:2]
    green = value[2:4]
    blue = value[4:6]

    red = int(red, 16)
    green = int(green, 16)
    blue = int(blue, 16)

    return (red, green, blue)


def rgb_to_hex(rgb: RGB) -> str:
    """(212, 63, 58) -> '#d43f3a'."""
    red = rgb[0]
    green = rgb[1]
    blue = rgb[2]

    # 02x: lowercase hex, always 2 digits (e.g. 6 -> "06")
    red_hex = format(red, "02x")
    green_hex = format(green, "02x")
    blue_hex = format(blue, "02x")

    res = "#" + red_hex + green_hex + blue_hex

    return res


def rgb_to_lab(rgb: RGB) -> LAB:
    """RGB (0-255) to CIELAB (L in 0-100)."""
    red = rgb[0]
    green = rgb[1]
    blue = rgb[2]

    # rgb2lab expects an image (height x width x 3) with values in 0-1
    pixel = np.array([red, green, blue], dtype=float)
    pixel = pixel.reshape((1, 1, 3))
    pixel = pixel / 255.0

    lab_pixel = rgb2lab(pixel)
    lab_pixel = lab_pixel[0, 0]

    # plain floats, so the result can be saved as JSON
    lightness = float(lab_pixel[0])
    green_red = float(lab_pixel[1])
    blue_yellow = float(lab_pixel[2])

    return (lightness, green_red, blue_yellow)


def rgb_to_hsv(rgb: RGB) -> tuple[float, float, float]:
    """RGB (0-255) to hue in degrees (0-360), saturation and value (0-1)."""
    red = rgb[0]
    green = rgb[1]
    blue = rgb[2]

    red = red / 255
    green = green / 255
    blue = blue / 255

    # colorsys works with values in 0-1
    hue, sat, val = colorsys.rgb_to_hsv(red, green, blue)

    hue = hue * 360

    return (hue, sat, val)
