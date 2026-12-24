"""Mock data and fakes for the UI tests (no Spotify, no network)."""

from src.services.analysis import AnalysisResult
from src.spotify.models import Playlist, Track


def make_track(index: int) -> Track:
    """A usable Track with a placeholder cover."""
    return Track(
        id=f"t{index}",
        uri=f"spotify:track:t{index}",
        name=f"Song {index}",
        artists=("Artist",),
        album_id=f"a{index}",
        album_name=f"Album {index}",
        image_url="https://placehold.co/300",
    )


def make_tracks(count: int) -> list[Track]:
    """A list of ``count`` usable tracks."""
    return [make_track(i) for i in range(count)]


def make_playlist() -> Playlist:
    """A playlist owned by the fake user."""
    return Playlist("p1", "My mix", "me", False, 6, None, "s1")


def make_result(source: Playlist, tracks: list[Track]) -> AnalysisResult:
    """A ready AnalysisResult built from the given tracks, without palettes."""
    return AnalysisResult(
        source=source,
        tracks=tracks,
        palettes={},
        preset_counts={"Red": 3, "Blue": 2, "Pink": 1, "Green": 0},
        preset_tracks={"Red": tracks[:3], "Blue": tracks[3:5], "Pink": tracks[5:6]},
        palette_points=[(0, 0.8), (210, 0.6), (330, 0.4)],
    )


class FakeClient:  # pylint: disable=too-few-public-methods
    """Stands in for SpotifyClient with canned playlists."""

    user_id = "me"

    def __init__(self, playlists=None):
        self._playlists = playlists if playlists is not None else []

    def playlists(self):
        """Return the canned playlists."""
        return self._playlists


class FakeExporter:
    """Stands in for Exporter and records what the tabs ask it to do."""

    def __init__(self, reorder_error: str | None = None, undoable: bool = False):
        self.saved = []  # (color_key, name) of each save_as_new
        self.reordered = []  # each reordered source
        self.undone = []  # each undone source
        self._reorder_error = reorder_error  # message to raise, or None
        self._undoable = undoable

    def save_as_new(
        self, source, color_key, tracks, name
    ):  # pylint: disable=unused-argument
        """Record one save and return a fake playlist id."""
        self.saved.append((color_key, name))
        return "new"

    def reorder_original(self, source, ordered):  # pylint: disable=unused-argument
        """Record a reorder, or raise the configured error."""
        if self._reorder_error is not None:
            raise ValueError(self._reorder_error)
        self.reordered.append(source)

    def can_undo(self, source):  # pylint: disable=unused-argument
        """True if a reorder can be undone."""
        return self._undoable

    def undo_reorder(self, source):
        """Record an undo."""
        self.undone.append(source)
