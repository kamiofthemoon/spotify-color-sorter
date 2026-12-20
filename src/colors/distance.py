"""Perceptual color distances in CIELAB."""

from skimage.color import deltaE_ciede2000  # pylint: disable=no-name-in-module

from src.colors.conversion import LAB
from src.colors.extraction import Palette

SHARE_PENALTY = 20.0


def delta_e(lab1: LAB, lab2: LAB) -> float:
    """CIEDE2000 distance between two Lab colors; 0 means the same color."""
    return float(deltaE_ciede2000(lab1, lab2))


def palette_distance(palette: Palette, wanted_lab: LAB) -> float:
    """Smallest ΔE from a palette color to wanted_lab, penalizing small shares."""

    distances = [
        delta_e(color.lab, wanted_lab) + SHARE_PENALTY * (1 - color.share)
        for color in palette.colors
    ]

    return min(distances)
