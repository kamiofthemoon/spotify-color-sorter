"""Fakes and helpers shared by the UI tests."""

from streamlit.testing.v1 import AppTest

from src.services.analysis import AnalysisResult
from tests.helpers import make_track
from tests.test_models import make_playlist


def run_app(function, *args):
    """Run a function that draws widgets as a Streamlit app."""

    def script(function, args):
        function(*args)

    app = AppTest.from_function(script, default_timeout=30, args=(function, args))
    return app.run()


def find_button(app, label):
    """The button with this label."""
    return next(button for button in app.button if button.label == label)


def make_tracks(count):
    """Tracks t0, t1, ... each from its own album."""
    return [make_track(f"t{i}", f"a{i}") for i in range(count)]


def make_result(**changes):
    """Analysis of a playlist with 6 tracks; keyword arguments override fields."""
    tracks = make_tracks(6)
    fields = {
        "source": make_playlist(name="My mix"),
        "tracks": tracks,
        "palettes": {},
        "preset_counts": {"Red": 3, "Blue": 2, "Pink": 1, "Green": 0},
        "preset_tracks": {"Red": tracks[:3], "Blue": tracks[3:5], "Pink": tracks[5:]},
        "palette_points": [(0, 0.8), (210, 0.6), (330, 0.4)],
    }
    fields.update(changes)
    return AnalysisResult(**fields)


class FakeClient:  # pylint: disable=too-few-public-methods
    """Imitates SpotifyClient with a fixed list of playlists."""

    user_id = "me"

    def __init__(self, playlists=()):
        self._playlists = list(playlists)

    def playlists(self):
        """The given playlists."""
        return self._playlists


class FakeExporter:
    """Imitates Exporter: remembers the calls instead of changing Spotify."""

    def __init__(self, error=None):
        self.saved = []  # (color_key, name) pairs
        self.reordered = False
        self._error = error

    def save_as_new(self, _source, color_key, _tracks, name):
        """Remember the saved playlist."""
        self.saved.append((color_key, name))

    def reorder_original(self, _source, _ordered):
        """Reorder, or raise the given error."""
        if self._error:
            raise ValueError(self._error)
        self.reordered = True

    def can_undo(self, _source):
        """True after a reorder."""
        return self.reordered

    def undo_reorder(self, _source):
        """Go back to the original order."""
        self.reordered = False
