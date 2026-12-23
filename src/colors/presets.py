"""Preset colors and the classification of colors and palettes."""

from src.colors.conversion import RGB, rgb_to_hsv
from src.colors.extraction import Palette

PRESETS = (
    "Red",
    "Orange",
    "Yellow",
    "Green",
    "Blue",
    "Purple",
    "Pink",
    "Brown",
    "Black",
    "White",
    "Gray",
)


BLACK_MAX_VALUE = 0.2  # darker colors look black
GRAY_MAX_SATURATION = 0.15  # less saturated colors are white or gray
WHITE_MIN_VALUE = 0.85  # lighter neutral colors are white
BROWN_MAX_VALUE = 0.6  # darker orange is brown
PINK_MAX_SATURATION = 0.5  # paler and...
PINK_MIN_VALUE = 0.8  # ...lighter red is pink

# Hue limits in degrees, shared by the brown and pink rules and HUE_RANGES.
RED_END = 15
ORANGE_END = 45
PINK_END = 345

MIN_WEIGHT = 0.2  # neutral colors still count a little when weighting by saturation

# Upper end of each hue range; red appears twice because hue is a circle.
HUE_RANGES = [
    (RED_END, "Red"),
    (ORANGE_END, "Orange"),
    (70, "Yellow"),
    (165, "Green"),
    (255, "Blue"),
    (290, "Purple"),
    (PINK_END, "Pink"),
    (360, "Red"),
]


def classify_color(rgb: RGB) -> str:
    """Preset of one color: achromatic first, then brown and light pink, then hue."""
    hue, sat, val = rgb_to_hsv(rgb)

    # very dark colors look black whatever their hue or saturation
    if val < BLACK_MAX_VALUE:
        return "Black"

    # neutral colors have no meaningful hue, so they are decided before it
    if sat < GRAY_MAX_SATURATION:
        return "White" if val > WHITE_MIN_VALUE else "Gray"

    # brown is a dark orange
    if RED_END <= hue < ORANGE_END and val < BROWN_MAX_VALUE:
        return "Brown"

    # pale, light red looks pink
    is_red_hue = hue < RED_END or hue >= PINK_END
    if is_red_hue and sat < PINK_MAX_SATURATION and val > PINK_MIN_VALUE:
        return "Pink"

    for upper_limit, preset_name in HUE_RANGES:
        if hue < upper_limit:
            return preset_name

    return "Red"  # unreachable: hue is always below 360


def classify_palette(
    palette: Palette, min_share: float = 0.25, weight_by_saturation: bool = False
) -> list[str]:
    """Presets covering at least min_share of the cover, largest first.

    Shares of colors with the same preset are added up. If no preset reaches
    min_share, the preset of the dominant color is used. The accent's preset
    is added at the end if it is not already there.

    With weight_by_saturation, vivid colors count more than neutral ones
    (used by the evaluation).
    """
    totals = {}

    for color in palette.colors:
        preset_name = classify_color(color.rgb)
        contribution = color.share
        if weight_by_saturation:
            contribution = color.share * _color_weight(color.rgb)
        totals[preset_name] = totals.get(preset_name, 0) + contribution

    # weighted contributions no longer add up to 1, so they are scaled back
    if weight_by_saturation:
        total = sum(totals.values())
        for name, value in totals.items():
            totals[name] = value / total

    presets = [name for name, share in totals.items() if share >= min_share]
    presets.sort(key=lambda name: totals[name], reverse=True)

    if not presets:
        presets = [classify_color(palette.dominant.rgb)]

    if palette.accent is not None:
        accent_name = classify_color(palette.accent.rgb)
        if accent_name not in presets:
            presets.append(accent_name)

    return presets


def _color_weight(rgb: RGB) -> float:
    """How much a color counts when weighting: MIN_WEIGHT plus its HSV chroma."""
    _, sat, val = rgb_to_hsv(rgb)
    # sat * val, not sat alone: near-black colors can have a high saturation
    return MIN_WEIGHT + sat * val
