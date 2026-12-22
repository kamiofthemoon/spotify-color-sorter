"""Palette extraction from album covers."""

import io
from dataclasses import asdict, dataclass

from colorthief import ColorThief
import numpy as np
from PIL import Image
from skimage.color import rgb2lab  # pylint: disable=no-name-in-module
from sklearn.cluster import KMeans

from src.colors.conversion import LAB, RGB, rgb_to_lab, rgb_to_hsv

# Increment the version when the algorithm changes to invalidate cached palettes.
METHOD = "kmeans-v1"
SIZE = 64  # covers are resized to SIZE x SIZE before clustering
SEED = 0  # fixed seed: the same cover always gives the same palette
MIN_ACCENT_SHARE = 0.05  # color must cover at least 5%
MIN_ACCENT_VALUE = 0.2  # color must not be too dark
MIN_ACCENT_SATURATION = 0.25  # color must be saturated enough

COLORTHIEF_WHITE = 250  # colorthief skips pixels with all channels above this


@dataclass(frozen=True)
class PaletteColor:
    """One color of a cover and the part of the image it covers."""

    rgb: RGB
    lab: LAB
    share: float


def _color_from_dict(data: dict) -> PaletteColor:
    """Convert a dictionary into a PaletteColor; JSON lists become tuples again."""
    return PaletteColor(
        rgb=tuple(data["rgb"]), lab=tuple(data["lab"]), share=data["share"]
    )


@dataclass(frozen=True)
class Palette:
    """Colors of a cover, sorted by share (largest first), plus an optional accent."""

    colors: tuple[PaletteColor, ...]
    accent: PaletteColor | None = None

    @property
    def dominant(self) -> PaletteColor:
        """Return the most dominant color in this palette."""
        return self.colors[0]

    def to_dict(self) -> dict:
        """Convert the palette into a dictionary."""
        accent = asdict(self.accent) if self.accent is not None else None
        return {"colors": [asdict(color) for color in self.colors], "accent": accent}

    @classmethod
    def from_dict(cls, data: dict) -> "Palette":
        """Inverse of to_dict; JSON lists become tuples again."""
        # transform the color list into a PaletteColor tuple
        colors = tuple(_color_from_dict(color) for color in data["colors"])
        # transform accent, in case it exists
        accent = (
            _color_from_dict(data["accent"]) if data["accent"] is not None else None
        )
        return cls(colors=colors, accent=accent)


def _pixels(image: Image.Image) -> tuple[np.ndarray, np.ndarray]:
    """RGB and Lab pixel tables (one row per pixel) of the resized cover."""
    # convert the image to RGB and resize it
    image = image.convert("RGB").resize((SIZE, SIZE))

    # convert the image pixels into a NumPy array
    rgb_pixels = np.asarray(image, dtype=float).reshape(-1, 3)

    # convert RGB pixels to LAB
    lab_pixels = rgb2lab(rgb_pixels.reshape(1, -1, 3) / 255).reshape(-1, 3)

    return rgb_pixels, lab_pixels


def extract_palette(image: Image.Image, k: int = 5) -> Palette:
    """Palette of up to k colors: 64x64, k-means in CIELAB, sorted by share."""

    rgb_pixels, lab_pixels = _pixels(image)

    # find the number of different colors
    n_colors = min(k, len(np.unique(rgb_pixels, axis=0)))

    kmeans = KMeans(n_clusters=n_colors, n_init=4, random_state=SEED).fit(lab_pixels)

    # create a list with the extracted colors
    colors = []

    for cluster in range(n_colors):
        msk = kmeans.labels_ == cluster  # pixels of this cluster
        share = float(msk.mean())  # mean of True/False = fraction of pixels
        # calculate the average RGB color
        rgb = tuple(int(round(value)) for value in rgb_pixels[msk].mean(axis=0))
        # convert the RGB color to LAB
        lab = rgb_to_lab(rgb)

        color = PaletteColor(rgb=rgb, lab=lab, share=share)

        colors.append(color)

    # sort colors by their percentage, from highest to lowest
    colors = sorted(colors, key=lambda color: color.share, reverse=True)

    accent = _pick_accent(colors)

    return Palette(colors=tuple(colors), accent=accent)


def _colorthief_colors(image: Image.Image, k: int) -> list[RGB]:
    """Up to k distinct colors found by colorthief's median cut, cleaned up."""
    # colorthief reads files, so the small cover is saved in memory (PNG: lossless)
    small = image.convert("RGB").resize((SIZE, SIZE))
    buffer = io.BytesIO()
    small.save(buffer, format="PNG")
    buffer.seek(0)
    raw_colors = ColorThief(buffer).get_palette(color_count=k, quality=1)

    # colorthief pads small palettes with repeated, made-up colors and may return 256
    colors = [tuple(int(min(value, 255)) for value in color) for color in raw_colors]
    return list(dict.fromkeys(colors))  # remove duplicates, keep order


def extract_palette_colorthief(image: Image.Image, k: int = 5) -> Palette:
    """Median-cut palette (colorthief), shares by nearest color; evaluation only."""
    rgb_pixels, lab_pixels = _pixels(image)

    # colorthief ignores near-white pixels and fails if no other pixel is left
    if (rgb_pixels > COLORTHIEF_WHITE).all():
        rgb = tuple(int(round(value)) for value in rgb_pixels.mean(axis=0))
        return Palette(colors=(PaletteColor(rgb=rgb, lab=rgb_to_lab(rgb), share=1.0),))

    colors_rgb = _colorthief_colors(image, k)

    # index of the closest palette color for every pixel (squared distance in Lab)
    palette_lab = np.array([rgb_to_lab(rgb) for rgb in colors_rgb])
    differences = lab_pixels[:, None, :] - palette_lab[None, :, :]
    labels = (differences**2).sum(axis=2).argmin(axis=1)

    colors = []
    for index, rgb in enumerate(colors_rgb):
        share = float((labels == index).mean())
        # padding colors usually get no pixels (or only a few blended border ones)
        if share == 0:
            continue
        colors.append(PaletteColor(rgb=rgb, lab=rgb_to_lab(rgb), share=share))

    colors.sort(key=lambda color: color.share, reverse=True)
    return Palette(colors=tuple(colors), accent=_pick_accent(colors))


def _pick_accent(colors: list[PaletteColor]) -> PaletteColor | None:
    """Most saturated color covering at least 5% and not near-black, else None."""
    candidates = []
    for color in colors:
        _, sat, val = rgb_to_hsv(color.rgb)
        # very dark colors can be highly saturated but still look black
        if color.share >= MIN_ACCENT_SHARE and val >= MIN_ACCENT_VALUE:
            candidates.append((sat, color))
    if not candidates:
        return None
    best_sat, best_color = max(candidates, key=lambda pair: pair[0])

    if best_sat < MIN_ACCENT_SATURATION:
        return None

    return best_color
