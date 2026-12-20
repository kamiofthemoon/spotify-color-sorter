import json
from dataclasses import FrozenInstanceError

import pytest

from src.colors.extraction import PaletteColor, Palette


def make_palette():
    """Create a test palette"""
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
