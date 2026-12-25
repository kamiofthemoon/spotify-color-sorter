import colorsys
import random

import pytest

from src.colors.conversion import rgb_to_lab
from src.colors.extraction import Palette, PaletteColor
from src.sorting.gradient import order, smoothness
from src.spotify.models import Track

# hue of each colorful test cover; four reds sit on both sides of 0/360
HUES = {"r1": 350, "r2": 5, "g": 120, "b": 240, "r3": 355, "r4": 10}
REDS = {"r1", "r2", "r3", "r4"}
# lightness values for the step test, shuffled on purpose
VALUES = [0.4, 1.0, 0.6, 0.8]
METHODS = ["Hue", "Step", "Nearest neighbor"]


def _make_color(hue, value=1):
    """Fully saturated RGB color of a hue in degrees; value sets the lightness."""
    rgb = colorsys.hsv_to_rgb(hue / 360, 1, value)
    return tuple(round(component * 255) for component in rgb)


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


def _two_segment_data():
    """Greens (120) and green-cyans (170) at four lightness values each."""
    palettes = {}
    for value in VALUES:
        palettes[f"g{value}"] = _palette(_make_color(120, value))
        palettes[f"c{value}"] = _palette(_make_color(170, value))

    tracks = [_make_track(track_id) for track_id in palettes]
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
@pytest.mark.parametrize("method", METHODS)
def test_order_keeps_the_same_tracks(method):
    tracks, palettes = _setup_data()

    res = order(tracks, palettes, method)

    assert sorted(_ids(res)) == sorted(_ids(tracks))


# the four reds stay together, although their hues are on both sides of 0/360
@pytest.mark.parametrize("method", METHODS)
def test_reds_are_not_split(method):
    tracks, palettes = _setup_data()

    res_ids = _ids(order(tracks, palettes, method))
    positions = sorted(res_ids.index(track_id) for track_id in REDS)

    assert positions == list(range(positions[0], positions[0] + len(REDS)))


# neutral covers follow the colorful ones, dark to light; tracks without a palette last
@pytest.mark.parametrize("method", METHODS)
def test_neutral_and_missing_at_the_end(method):
    tracks, palettes = _setup_data()

    res_ids = _ids(order(tracks, palettes, method))

    assert res_ids[-3:] == ["k", "w", "m"]


# an empty playlist gives an empty order
@pytest.mark.parametrize("method", METHODS)
def test_order_empty(method):
    assert not order([], {}, method)


# a single cover has no neighbors
def test_smoothness_single_track():
    tracks, palettes = _setup_data()

    res = smoothness(tracks[:1], palettes)

    assert res == 0.0
    assert isinstance(res, float)


# every method beats the original order (Hue, NN 329.2; Step 335.4; original 382.8)
@pytest.mark.parametrize("method", METHODS)
def test_order_is_smoother(method):
    tracks, palettes = _setup_data()

    ordered = order(tracks, palettes, method)

    assert smoothness(ordered, palettes) < smoothness(tracks, palettes)


# tracks without a palette are skipped by the score
def test_smoothness_skips_missing_palette():
    tracks, palettes = _setup_data()

    with_missing = smoothness(tracks, palettes)
    without_missing = smoothness(tracks[:-1], palettes)

    assert with_missing == pytest.approx(without_missing)


def _lightness_in_order(result, palettes, prefix):
    """Lightness (L in Lab) of the tracks whose id starts with prefix, in order."""
    lightness = []
    for track in result:
        if track.id.startswith(prefix):
            lightness.append(palettes[track.id].dominant.lab[0])
    return lightness


# lightness goes up in the green segment and down in the next one
def test_step_alternates_lightness():
    tracks, palettes = _two_segment_data()

    res = order(tracks, palettes, "Step")
    greens = _lightness_in_order(res, palettes, "g")
    cyans = _lightness_in_order(res, palettes, "c")

    assert greens == sorted(greens)
    assert cyans == sorted(cyans, reverse=True)


# all greens come before all green-cyans
def test_step_segments_are_not_mixed():
    tracks, palettes = _two_segment_data()

    res_ids = _ids(order(tracks, palettes, "Step"))

    assert [track_id[0] for track_id in res_ids] == ["g"] * 4 + ["c"] * 4


# 40 random hues: the path is much smoother than the original order (261 vs 2228)
def test_nearest_neighbor_on_random_colors():
    rng = random.Random(0)
    palettes = {}
    for i in range(40):
        palettes[f"t{i}"] = _palette(_make_color(rng.uniform(0, 360)))
    tracks = [_make_track(track_id) for track_id in palettes]

    ordered = order(tracks, palettes, "Nearest neighbor")

    assert smoothness(ordered, palettes) < smoothness(tracks, palettes)
