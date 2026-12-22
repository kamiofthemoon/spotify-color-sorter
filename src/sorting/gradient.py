"""Gradient orders: covers arranged so that colors change smoothly."""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

from src.colors.conversion import rgb_to_hsv
from src.colors.distance import delta_e
from src.colors.extraction import Palette, PaletteColor

# Track is imported only for type hints, so sorting/ does not depend on spotify/.
if TYPE_CHECKING:
    from src.spotify.models import Track

# A track and the color that represents its cover.
Item = tuple["Track", PaletteColor]


def _hue(color: PaletteColor) -> float:
    """Hue of a palette color, in degrees (0-360)."""
    return rgb_to_hsv(color.rgb)[0]


def _key_color(palette: Palette) -> PaletteColor:
    """Color that represents a cover: the accent if there is one, else the dominant."""
    if palette.accent is not None:
        return palette.accent
    return palette.dominant


def _split(
    tracks: list[Track], palettes: dict[str, Palette]
) -> tuple[list[Item], list[Item], list[Track]]:
    """Colorful covers (with an accent), neutral covers and tracks without a palette."""
    colorful = []
    neutral = []
    missing = []

    for track in tracks:
        palette = palettes.get(track.album_id)
        if palette is None:
            missing.append(track)
            continue
        if palette.accent is not None:
            colorful.append((track, palette.accent))
        else:
            # no accent: black, white or gray, whose hue means nothing
            neutral.append((track, palette.dominant))

    return colorful, neutral, missing


def _start_hue(items: list[Item]) -> float:
    """Hue right after the largest gap in the hue circle, where the order starts."""
    hues = []

    for _, color in items:
        hues.append(_hue(color))

    hues.sort()

    if len(hues) < 2:
        return 0.0

    # gap from each hue to the next one; the last gap wraps around 360
    gaps = []

    for i, hue in enumerate(hues):
        next_hue = hues[(i + 1) % len(hues)]
        gaps.append((next_hue - hue) % 360)

    largest = gaps.index(max(gaps))
    return hues[(largest + 1) % len(hues)]


def _shifted_hue(color: PaletteColor, start: float) -> float:
    """Hue measured from start, so the circle is cut at the largest gap."""
    return (_hue(color) - start) % 360


def sort_by_hue(items: list[Item]) -> list[Item]:
    """Order by hue, starting after the largest gap so reds are not split."""
    start = _start_hue(items)
    return sorted(items, key=lambda pair: _shifted_hue(pair[1], start))


SEGMENTS = 8  # hue circle split into 8 segments of 45 degrees
MAX_TWO_OPT_PASSES = 3  # limits the time spent on large playlists


def step_sort(items: list[Item], segments: int = SEGMENTS) -> list[Item]:
    """Hue segments of 45 degrees, lightness alternating up and down between them."""
    start = _start_hue(items)

    def step_key(pair):
        """Segment first, then lightness: up in even segments, down in odd ones."""
        color = pair[1]

        segment = int(_shifted_hue(color, start) / 360 * segments)

        lightness = color.lab[0]

        # odd segments go from light to dark, so neighbors across segments match
        if segment % 2 == 1:
            return (segment, -lightness)
        return (segment, lightness)

    return sorted(items, key=step_key)


def _distance_matrix(items: list[Item]) -> np.ndarray:
    """Euclidean distance in Lab between every pair of items (n x n table)."""
    lab = []
    for _, color in items:
        lab.append(color.lab)
    lab = np.array(lab)

    # every color minus every color, then the length of each difference
    differences = lab[:, None, :] - lab[None, :, :]
    return np.sqrt((differences**2).sum(axis=2))


def _darkest_index(items: list[Item]) -> int:
    """Position of the item with the lowest lightness (L in Lab)."""
    darkest = 0
    for i, (_, color) in enumerate(items):
        if color.lab[0] < items[darkest][1].lab[0]:
            darkest = i
    return darkest


def _closest(last: int, remaining: set[int], dist: np.ndarray) -> int:
    """Position, among the remaining ones, of the color closest to last."""
    closest = None
    for j in remaining:
        if closest is None or dist[last][j] < dist[last][closest]:
            closest = j
    return closest


def _two_opt(path: list[int], dist: np.ndarray) -> list[int]:
    """Reverse parts of the path while that makes it shorter."""
    for _ in range(MAX_TWO_OPT_PASSES):
        improved = False
        # the first and the last item stay in place
        for i in range(1, len(path) - 2):
            for j in range(i + 1, len(path) - 1):
                a = path[i - 1]
                b = path[i]
                c = path[j]
                d = path[j + 1]

                # reversing path[i..j] replaces edges a-b and c-d with a-c and b-d
                before = dist[a][b] + dist[c][d]
                after = dist[a][c] + dist[b][d]

                if after < before:
                    path[i : j + 1] = path[i : j + 1][::-1]
                    improved = True
        # a pass without improvements means the path cannot get shorter this way
        if not improved:
            break
    return path


def nearest_neighbor_sort(items: list[Item]) -> list[Item]:
    """Greedy path through the closest colors, starting from the darkest, then 2-opt."""
    if len(items) < 3:
        return list(items)

    # Lab distance, not ΔE: n x n ΔE calls would be far too slow for big playlists
    dist = _distance_matrix(items)

    # path holds positions in items; the darkest cover goes first
    path = [_darkest_index(items)]
    remaining = set(range(len(items)))
    remaining.remove(path[0])

    # always go to the closest cover not used yet
    while remaining:
        next_index = _closest(path[-1], remaining, dist)
        path.append(next_index)
        remaining.remove(next_index)

    path = _two_opt(path, dist)

    ordered = []
    for i in path:
        ordered.append(items[i])
    return ordered


# Method names as shown in the UI; every method takes and returns a list of items.
METHODS = {
    "Hue": sort_by_hue,
    "Step": step_sort,
    "Nearest neighbor": nearest_neighbor_sort,
}


def order(
    tracks: list[Track], palettes: dict[str, Palette], method: str
) -> list[Track]:
    """Same tracks in gradient order: colorful, then neutral, then without a palette."""
    colorful, neutral, missing = _split(tracks, palettes)

    sorted_colorful = METHODS[method](colorful)
    # neutral covers from dark to light (L in Lab)
    sorted_neutral = sorted(neutral, key=lambda pair: pair[1].lab[0])

    # keep only the tracks from the (track, color) pairs
    res = []
    for track, _ in sorted_colorful:
        res.append(track)
    for track, _ in sorted_neutral:
        res.append(track)
    res.extend(missing)

    return res


def smoothness(ordered: list[Track], palettes: dict[str, Palette]) -> float:
    """Sum of ΔE between consecutive covers; lower means a smoother gradient."""
    colors = []
    for track in ordered:
        palette = palettes.get(track.album_id)

        if palette is not None:
            colors.append(_key_color(palette))

    # zip(colors, colors[1:]) gives every pair of neighbors
    neighbors = list(zip(colors, colors[1:]))

    final_sum = 0.0

    for pair in neighbors:
        c1 = pair[0]
        c2 = pair[1]

        final_sum = final_sum + delta_e(c1.lab, c2.lab)

    return final_sum
