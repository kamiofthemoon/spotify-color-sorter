"""Playlist view: run the analysis, then show four tabs."""

import streamlit as st

from src.spotify.client import SpotifyClient
from src.spotify.models import Playlist

TAB_NAMES = ["Overview", "Presets", "Color picker", "Gradient"]


def _run_analysis(client: SpotifyClient, playlist: Playlist):
    """Analyze the playlist with a progress bar, or None if the service is missing."""
    try:
        from src.services import analysis  # pylint: disable=import-outside-toplevel

        analyze = getattr(analysis, "analyze", None)
    except ImportError:
        analyze = None
    if analyze is None:
        st.info("Analysis service not implemented yet.")
        return None

    progress_bar = st.progress(0.0, text="Analyzing covers…")

    def on_progress(done: int, total: int) -> None:
        share = done / total if total else 1.0
        progress_bar.progress(share, text=f"Analyzing covers… {done}/{total}")

    result = analyze(client, playlist, on_progress=on_progress)
    progress_bar.empty()
    return result


def _render_tabs(result) -> None:
    """Show the four tabs; each falls back to a stub until its module exists."""
    modules = ["overview_tab", "presets_tab", "picker_tab", "gradient_tab"]
    tabs = st.tabs(TAB_NAMES)
    for tab, name, module_name in zip(tabs, TAB_NAMES, modules):
        with tab:
            try:
                module = __import__(f"src.ui.{module_name}", fromlist=["render"])
                render_tab = getattr(module, "render", None)
            except ImportError:
                render_tab = None
            if render_tab is None:
                st.info(f"{name} tab not implemented yet.")
            else:
                render_tab(result)


def render(client: SpotifyClient, playlist: Playlist) -> None:
    """Show one playlist: a back button, the analysis, and the tabs."""
    if st.button("← Back to library"):
        st.session_state.selected = None
        st.rerun()

    st.header(playlist.name)
    result = _run_analysis(client, playlist)
    _render_tabs(result)
