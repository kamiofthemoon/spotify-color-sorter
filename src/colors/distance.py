"""Perceptual color distances in CIELAB."""

from skimage.color import deltaE_ciede2000  # pylint: disable=no-name-in-module

from src.colors.conversion import LAB


def delta_e(lab1: LAB, lab2: LAB) -> float:
    """CIEDE2000 distance between two Lab colors; 0 means the same color."""
    return float(deltaE_ciede2000(lab1, lab2))
