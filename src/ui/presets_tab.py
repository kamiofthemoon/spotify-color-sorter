"""Presets tab: pick colors and create one playlist per chosen preset."""

import streamlit as st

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


def _create_playlists(result, chosen: list[str]) -> None:
    """Create one playlist per chosen preset, if the export service exists."""
    try:
        from src.services import export  # pylint: disable=import-outside-toplevel

        save_as_new = getattr(export, "save_as_new", None)
    except ImportError:
        save_as_new = None
    if save_as_new is None:
        st.info("Export service not implemented yet.")
        return

    for name in chosen:
        tracks = result.preset_tracks.get(name, [])
        save_as_new(result.source, name, tracks, f"{result.source.name} · {name}")
    st.success(f"Created {len(chosen)} playlist(s).")


def render(result) -> None:
    """Show the preset checkboxes and a button to create the playlists."""
    if result is None:
        st.info("Run the analysis first.")
        return

    st.write("Pick one or more colors to turn into playlists.")
    chosen = _selected_presets(result.preset_counts)
    if st.button("Create playlists", disabled=not chosen):
        _create_playlists(result, chosen)
