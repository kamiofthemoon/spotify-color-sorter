"""Presets tab: pick colors and create one playlist per chosen preset."""

import streamlit as st

from src.ui.components import cover_grid, grid_cells
from src.ui.preset_style import preset_label, used_presets

COLUMNS = 3


def _selected_presets(counts: dict[str, int]) -> list[str]:
    """Show a checkbox per non-empty preset; return the checked names."""
    chosen = []
    for cell, name in grid_cells(used_presets(counts), COLUMNS):
        if cell.checkbox(preset_label(name, counts[name]), key=f"preset_{name}"):
            chosen.append(name)
    return chosen


def render(result, exporter) -> None:
    """Show the presets, a button that saves the chosen ones and their covers."""
    st.write("Pick one or more colors to turn into playlists.")
    chosen = _selected_presets(result.preset_counts)

    if st.button("Create playlists", disabled=not chosen):
        for name in chosen:
            title = f"{result.source.name} · {name}"
            exporter.save_as_new(result.source, name, result.preset_tracks[name], title)
        st.success(f"Saved {len(chosen)} playlist(s).")

    for name in chosen:
        st.subheader(preset_label(name, result.preset_counts[name]))
        cover_grid(result.preset_tracks[name])
