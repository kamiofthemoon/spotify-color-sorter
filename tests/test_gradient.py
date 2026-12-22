import colorsys

import pytest

from src.colors.conversion import rgb_to_lab
from src.colors.extraction import Palette, PaletteColor
from src.sorting.gradient import order, smoothness
from src.spotify.models import Track

# hue of each colorful test cover; four reds sit on both sides of 0/360
HUES = {"r1": 350, "r2": 5, "g": 120, "b": 240, "r3": 355, "r4": 10}
REDS = {"r1", "r2", "r3", "r4"}


def _make_color(hue):
    """Pure, fully saturated RGB color of a hue in degrees."""
    rgb = colorsys.hsv_to_rgb(hue / 360, 1, 1)
    return tuple(round(value * 255) for value in rgb)


def _palette(rgb, colorful=True):
    """One-color palette; colorful covers have the color as accent."""
    color = PaletteColor(rgb=rgb, lab=rgb_to_lab(rgb), share=1.0)
    return Palette(colors=(color,), accent=color if colorful else None)


def _make_track(track_id):
    """Track whose album_id is its own id, so palettes are keyed by track id."""
    return Track(
        id=track_id,
        uri=f"spotify:track:{track_id}",
        name=track_id,
        artists=("Test Artist",),
        album_id=track_id,
        album_name=track_id,
        image_url="test.jpg",
    )


def _setup_data():
    """Six colorful covers, black and white covers and a track without a palette."""
    palettes = {track_id: _palette(_make_color(hue)) for track_id, hue in HUES.items()}
    palettes["k"] = _palette((0, 0, 0), colorful=False)
    palettes["w"] = _palette((255, 255, 255), colorful=False)

    tracks = [_make_track(track_id) for track_id in [*HUES, "k", "w", "m"]]
    return tracks, palettes


def _ids(tracks):
    """Track ids, for comparing orders."""
    return [track.id for track in tracks]


# the largest gap is between green (120) and blue (240), so the order starts at blue
def test_hue_order():
    tracks, palettes = _setup_data()

    res = order(tracks, palettes, "Hue")

    assert _ids(res) == ["b", "r1", "r3", "r2", "r4", "g", "k", "w", "m"]


# no track is lost or added
def test_order_keeps_the_same_tracks():
    tracks, palettes = _setup_data()

    res = order(tracks, palettes, "Hue")

    assert sorted(_ids(res)) == sorted(_ids(tracks))


# the four reds stay together, although their hues are on both sides of 0/360
def test_reds_are_not_split():
    tracks, palettes = _setup_data()

    res_ids = _ids(order(tracks, palettes, "Hue"))
    positions = sorted(res_ids.index(track_id) for track_id in REDS)

    assert positions == list(range(positions[0], positions[0] + len(REDS)))


# neutral covers follow the colorful ones, dark to light; tracks without palette last
def test_neutral_and_missing_at_the_end():
    tracks, palettes = _setup_data()

    res_ids = _ids(order(tracks, palettes, "Hue"))

    assert res_ids[-3:] == ["k", "w", "m"]


# an empty playlist gives an empty order
def test_order_empty():
    assert not order([], {}, "Hue")


# a single cover has no neighbors
def test_smoothness_single_track():
    tracks, palettes = _setup_data()

    res = smoothness(tracks[:1], palettes)

    assert res == 0.0
    assert isinstance(res, float)


# the hue order is smoother than the original order (329.2 vs 375.7)
def test_hue_order_is_smoother():
    tracks, palettes = _setup_data()

    ordered = order(tracks, palettes, "Hue")

    assert smoothness(ordered, palettes) < smoothness(tracks, palettes)


# tracks without a palette are skipped by the score
def test_smoothness_skips_missing_palette():
    tracks, palettes = _setup_data()

    with_missing = smoothness(tracks, palettes)
    without_missing = smoothness(tracks[:-1], palettes)

    assert with_missing == pytest.approx(without_missing)
