"""Playlist view: run the analysis, then show four tabs."""

import sqlite3

import streamlit as st

from src.services.analysis import AnalysisResult, analyze
from src.services.export import Exporter
from src.spotify.client import SpotifyClient
from src.spotify.models import Playlist
from src.ui import gradient_tab, overview_tab, picker_tab, presets_tab

TABS = {
    "Overview": overview_tab,
    "Presets": presets_tab,
    "Color picker": picker_tab,
    "Gradient": gradient_tab,
}


def _run_analysis(
    client: SpotifyClient, playlist: Playlist, conn: sqlite3.Connection, slot
) -> AnalysisResult:
    """Analyze the playlist, showing a progress bar inside `slot`."""
    progress_bar = slot.progress(0.0, text="Analyzing covers…")

    def on_progress(done: int, total: int) -> None:
        progress_bar.progress(done / total, text=f"Analyzing covers… {done}/{total}")

    result = analyze(client, playlist, conn, on_progress)
    slot.empty()
    return result


def _get_result(
    client: SpotifyClient, playlist: Playlist, conn: sqlite3.Connection
) -> AnalysisResult:
    """Result kept from the last rerun, or a new analysis for another playlist."""
    # The slot is always here, so the tabs below keep the same position between
    # reruns; otherwise the first click would reset the open tab.
    slot = st.empty()
    result = st.session_state.get("result")
    if result is None or result.source != playlist:
        result = _run_analysis(client, playlist, conn, slot)
        st.session_state.result = result
    return result


def _render_tabs(result: AnalysisResult, exporter: Exporter, can_modify: bool) -> None:
    """Show the four tabs; a tab without render() is not implemented yet."""
    for tab, (name, module) in zip(st.tabs(list(TABS)), TABS.items()):
        with tab:
            render_tab = getattr(module, "render", None)
            if render_tab is None:
                st.info(f"{name} tab not implemented yet.")
            else:
                render_tab(result, exporter, can_modify)


def render(client: SpotifyClient, playlist: Playlist, conn: sqlite3.Connection) -> None:
    """Show one playlist: a back button, the analysis, and the tabs."""
    if st.button("← Back to library"):
        st.session_state.selected = None
        st.session_state.result = None  # reopening reads the playlist again
        st.rerun()

    st.header(playlist.name)
    result = _get_result(client, playlist, conn)
    can_modify = playlist.can_modify(client.user_id)
    _render_tabs(result, Exporter(client, conn), can_modify)
