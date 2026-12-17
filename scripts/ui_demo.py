"""Run the UI with mock data, without Spotify or the services.

Lets you click through the whole interface locally before the Spotify
integration and the color/sorting services are ready.

Run from the project root:
    PYTHONPATH=. streamlit run scripts/ui_demo.py
"""

import sys
import types
from dataclasses import dataclass, field

import streamlit as st

from src.spotify.models import Playlist, Track

PLAYLISTS = [
    Playlist("liked", "Liked Songs", "", False, 0, None, ""),
    Playlist("p1", "My mix", "me", False, 6, None, "s1"),
    Playlist("p2", "Shared with me", "other", False, 6, None, "s2"),
]
TRACKS = [
    Track(
        id=f"t{i}",
        uri=f"spotify:track:t{i}",
        name=f"Song {i}",
        artists=("Demo Artist",),
        album_id=f"a{i}",
        album_name=f"Album {i}",
        image_url=f"https://picsum.photos/seed/{i}/300",
    )
    for i in range(6)
]


@dataclass
class DemoResult:
    """Stands in for the AnalysisResult the services will return."""

    source: Playlist
    tracks: list
    preset_counts: dict
    preset_tracks: dict
    palettes: dict = field(default_factory=dict)
    palette_points: list = field(default_factory=list)


class DemoClient:  # pylint: disable=too-few-public-methods
    """A Spotify client that returns canned playlists."""

    user_id = "me"

    def playlists(self):
        """Return the demo playlists (minus Liked Songs, added by the view)."""
        return PLAYLISTS[1:]


def _install_fake_services() -> None:
    """Register fake services/colors/sorting modules so the tabs light up."""
    analysis = types.ModuleType("src.services.analysis")
    analysis.analyze = lambda client, playlist, on_progress=None: DemoResult(
        source=playlist,
        tracks=TRACKS,
        preset_counts={"Red": 3, "Blue": 2, "Pink": 1},
        preset_tracks={"Red": TRACKS[:3], "Blue": TRACKS[3:5], "Pink": TRACKS[5:]},
        palettes={t.album_id: [] for t in TRACKS},
        palette_points=[(0, 0.8), (210, 0.6), (330, 0.4), (120, 0.5)],
    )
    sys.modules["src.services.analysis"] = analysis

    export = types.ModuleType("src.services.export")
    export.save_as_new = lambda source, key, tracks, name: st.toast(f"Saved {name}")
    export.reorder_original = lambda source, ordered: st.toast("Reordered")
    export.undo_reorder = lambda source: st.toast("Undone")
    sys.modules["src.services.export"] = export

    picker = types.ModuleType("src.colors.picker")
    picker.closest_tracks = lambda tracks, palettes, rgb, tol: tracks[: 1 + tol // 20]
    sys.modules["src.colors.picker"] = picker

    gradient = types.ModuleType("src.sorting.gradient")
    gradient.order = lambda tracks, palettes, method: list(reversed(tracks))
    gradient.smoothness = lambda ordered, palettes: 42.0
    sys.modules["src.sorting.gradient"] = gradient


def main() -> None:
    """Route between the library and a playlist, like the real main.py."""
    _install_fake_services()
    st.set_page_config(page_title="UI demo", page_icon="🎨", layout="wide")
    st.title("🎨 Spotify Color Sorter — UI demo (mock data)")

    from src.ui import library_view, playlist_view  # pylint: disable=C0415

    selected = st.session_state.get("selected")
    if selected is None:
        library_view.render(DemoClient())
    else:
        playlist_view.render(DemoClient(), selected)


main()
