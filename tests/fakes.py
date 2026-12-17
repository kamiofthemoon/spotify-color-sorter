"""Mock data and fakes for the UI tests (no Spotify, no services)."""

from dataclasses import dataclass, field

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


@dataclass
class FakeResult:
    """Stands in for the AnalysisResult that services/analysis will return."""

    source: Playlist
    tracks: list
    preset_counts: dict
    preset_tracks: dict
    palettes: dict = field(default_factory=dict)
    palette_points: list = field(default_factory=list)


def make_result(source: Playlist, tracks: list) -> FakeResult:
    """A ready AnalysisResult built from the given tracks."""
    return FakeResult(
        source=source,
        tracks=tracks,
        preset_counts={"Red": 3, "Blue": 2, "Pink": 1, "Green": 0},
        preset_tracks={"Red": tracks[:3], "Blue": tracks[3:5], "Pink": tracks[5:6]},
        palettes={t.album_id: [] for t in tracks},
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
