"""Presets tab: pick colors and create one playlist per chosen preset."""

import streamlit as st

from src.ui.components import cover_grid

# Preset name -> emoji used as a colored hint on the button label.
PRESET_EMOJI = {
    "Red": "🔴",
    "Orange": "🟠",
    "Yellow": "🟡",
    "Green": "🟢",
    "Blue": "🔵",
    "Purple": "🟣",
    "Pink": "🌸",
    "Brown": "🟤",
    "Black": "⚫",
    "White": "⚪",
    "Gray": "⚙️",
}
COLUMNS = 3


def _selected_presets(counts: dict[str, int]) -> list[str]:
    """Show a checkbox per non-empty preset; return the checked names."""
    chosen = []
    names = [name for name in PRESET_EMOJI if counts.get(name, 0) > 0]
    for start in range(0, len(names), COLUMNS):
        cells = st.columns(COLUMNS)
        for cell, name in zip(cells, names[start : start + COLUMNS]):
            label = f"{PRESET_EMOJI[name]} {name} · {counts[name]}"
            if cell.checkbox(label, key=f"preset_{name}"):
                chosen.append(name)
    return chosen


def _preview(result, chosen: list[str]) -> None:
    """Show the covers of each chosen preset, like the color picker does."""
    for name in chosen:
        tracks = result.preset_tracks.get(name, [])
        st.subheader(f"{PRESET_EMOJI[name]} {name} · {len(tracks)}")
        cover_grid(tracks)


def _create_playlists(result, exporter, chosen: list[str]) -> None:
    """Create one playlist per chosen preset."""
    for name in chosen:
        tracks = result.preset_tracks.get(name, [])
        exporter.save_as_new(
            result.source, name, tracks, f"{result.source.name} · {name}"
        )
    st.success(f"Saved {len(chosen)} playlist(s).")


def render(result, exporter, can_modify) -> None:  # pylint: disable=unused-argument
    """Show the preset checkboxes and a button to create the playlists."""
    if result is None:
        st.info("Run the analysis first.")
        return

    st.write("Pick one or more colors to turn into playlists.")
    chosen = _selected_presets(result.preset_counts)
    if st.button("Create playlists", disabled=not chosen):
        _create_playlists(result, exporter, chosen)
    _preview(result, chosen)
