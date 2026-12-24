"""How each preset color looks in the interface, shared by the tabs."""

from typing import NamedTuple

from src.colors.presets import PRESETS


class PresetStyle(NamedTuple):
    """Emoji for labels and HEX color for charts."""

    emoji: str
    color: str


PRESET_STYLES = {
    "Red": PresetStyle("🔴", "#e74c3c"),
    "Orange": PresetStyle("🟠", "#e67e22"),
    "Yellow": PresetStyle("🟡", "#f1c40f"),
    "Green": PresetStyle("🟢", "#2ecc71"),
    "Blue": PresetStyle("🔵", "#3498db"),
    "Purple": PresetStyle("🟣", "#9b59b6"),
    "Pink": PresetStyle("🌸", "#ff79c6"),
    "Brown": PresetStyle("🟤", "#8d6e63"),
    "Black": PresetStyle("⚫", "#2c3e50"),
    "White": PresetStyle("⚪", "#ecf0f1"),
    "Gray": PresetStyle("⚙️", "#95a5a6"),
}


def used_presets(counts: dict[str, int]) -> list[str]:
    """Presets with at least one track, in the usual order."""
    return [name for name in PRESETS if counts.get(name, 0) > 0]


def preset_label(name: str, count: int) -> str:
    """Text such as '🔴 Red · 34'."""
    return f"{PRESET_STYLES[name].emoji} {name} · {count}"
