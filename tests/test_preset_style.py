from src.colors.presets import PRESETS
from src.ui.preset_style import PRESET_STYLES, preset_label, used_presets


def test_every_preset_has_a_style():
    assert set(PRESET_STYLES) == set(PRESETS)


def test_used_presets_skips_empty_ones_and_keeps_the_order():
    assert used_presets({"Blue": 2, "Green": 0, "Red": 3}) == ["Red", "Blue"]


def test_preset_label():
    assert preset_label("Red", 34) == "🔴 Red · 34"
