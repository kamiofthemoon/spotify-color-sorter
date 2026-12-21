"""Color picker: tracks whose covers are close to a chosen color."""

from __future__ import annotations

from typing import TYPE_CHECKING

from src.colors.conversion import RGB, rgb_to_lab
from src.colors.distance import palette_distance
from src.colors.extraction import Palette

# Track is imported only for type hints, so colors/ does not depend on spotify/.
if TYPE_CHECKING:
    from src.spotify.models import Track


def closest_tracks(
    tracks: list[Track],
    palettes: dict[str, Palette],
    target_rgb: RGB,
    tolerance: float,
) -> list[Track]:
    """Tracks whose palette is within tolerance (ΔE) of target_rgb, closest first."""
    # convert once, not once per track
    target_lab = rgb_to_lab(target_rgb)

    pairs = []  # (distance, track), kept together until sorted
    for track in tracks:
        # covers whose analysis failed have no palette
        palette = palettes.get(track.album_id)
        if palette is None:
            continue

        distance = palette_distance(palette, target_lab)
        if distance <= tolerance:
            pairs.append((distance, track))

    # stable sort: tracks with the same distance keep their playlist order
    pairs.sort(key=lambda pair: pair[0])

    return [track for _, track in pairs]
