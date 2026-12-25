"""Playlist view: run the analysis, then show four tabs."""

import sqlite3

import streamlit as st

from src.services.analysis import AnalysisResult, analyze
from src.services.export import Exporter
from src.spotify.client import SpotifyClient
from src.spotify.models import Playlist
from src.ui import gradient_tab, overview_tab, picker_tab, presets_tab

TABS = ["Overview", "Presets", "Color picker", "Gradient"]


def _get_result(
    client: SpotifyClient, playlist: Playlist, conn: sqlite3.Connection, loading
) -> AnalysisResult:
    """Result kept from the last rerun, or a new analysis with a progress bar."""
    result = st.session_state.get("result")
    if result is not None and result.source == playlist:
        return result

    def on_progress(done: int, total: int) -> None:
        loading.progress(done / total, text=f"Analyzing covers… {done}/{total}")

    loading.progress(0.0, text="Loading tracks…")
    result = analyze(client, playlist, conn, on_progress)
    loading.progress(1.0, text="Preparing tabs…")
    st.session_state.result = result
    return result


def _render_tabs(result: AnalysisResult, exporter: Exporter, can_modify: bool) -> None:
    """Show the four tabs."""
    overview, presets, picker, gradient = st.tabs(TABS)
    with overview:
        overview_tab.render(result)
    with presets:
        presets_tab.render(result, exporter)
    with picker:
        picker_tab.render(result, exporter)
    with gradient:
        gradient_tab.render(result, exporter, can_modify)


def render(client: SpotifyClient, playlist: Playlist, conn: sqlite3.Connection) -> None:
    """Show one playlist: a back button, the analysis, and the tabs."""
    if st.button("← Back to library"):
        st.session_state.selected = None
        st.session_state.result = None  # reopening reads the playlist again
        st.session_state.pop("picked_album", None)  # forget the color-picker choice
        st.session_state.pop("choosing_cover", None)
        st.rerun()

    st.header(playlist.name)
    loading = st.empty()
    try:
        result = _get_result(client, playlist, conn, loading)
        can_modify = playlist.can_modify(client.user_id)
        _render_tabs(result, Exporter(client, conn), can_modify)
    finally:
        loading.empty()  # after the tabs are ready
