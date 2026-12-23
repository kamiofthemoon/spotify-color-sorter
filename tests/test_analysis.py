import pytest
import requests
from PIL import Image, UnidentifiedImageError

from src.colors.conversion import rgb_to_lab
from src.colors.extraction import Palette, PaletteColor
from src.colors.presets import PRESETS
from src.services import analysis
from src.services.analysis import (
    _analyze_covers,
    _group_by_preset,
    _palette_points,
    analyze,
)
from src.spotify.models import LIKED_SONGS_ID, Playlist, Track
from src.storage.database import connect

RED = (220, 30, 30)
BLUE = (30, 60, 220)


def _track(track_id, album_id, image_url="https://example.com/cover.jpg"):
    """Track for tests; only id, album_id and image_url matter to the analysis."""
    return Track(
        id=track_id,
        uri=f"spotify:track:{track_id}",
        name=f"Track {track_id}",
        artists=("Test Artist",),
        album_id=album_id,
        album_name=f"Album {album_id}",
        image_url=image_url,
    )


def _color(rgb, share):
    """PaletteColor with its real Lab value."""
    return PaletteColor(rgb=rgb, lab=rgb_to_lab(rgb), share=share)


def _setup_data():
    """Three palettes and five tracks, one of them without a palette."""
    palettes = {
        # all red: accent red, preset Red
        "red": Palette(colors=(_color(RED, 1.0),), accent=_color(RED, 1.0)),
        # black with a small blue logo: accent blue, presets Black and Blue
        "black_logo": Palette(
            colors=(_color((0, 0, 0), 0.9), _color(BLUE, 0.1)),
            accent=_color(BLUE, 0.1),
        ),
        # all white: no accent, preset White
        "white": Palette(colors=(_color((255, 255, 255), 1.0),)),
    }
    tracks = [
        _track("t1", "red"),
        _track("t2", "black_logo"),
        _track("t3", "white"),
        _track("t4", "red"),  # same album as t1
        _track("t5", "missing"),  # no palette
    ]
    return tracks, palettes


def _ids(tracks):
    """Track ids, for comparing lists of tracks."""
    return [track.id for track in tracks]


# every preset is counted; two tracks share the red album
def test_preset_counts():
    tracks, palettes = _setup_data()

    counts, _ = _group_by_preset(tracks, palettes)

    assert counts["Red"] == 2
    assert counts["Blue"] == 1
    assert counts["Black"] == 1
    assert counts["White"] == 1
    assert counts["Green"] == 0


# the black cover with a blue logo belongs to both Black and Blue
def test_preset_tracks():
    tracks, palettes = _setup_data()

    _, preset_tracks = _group_by_preset(tracks, palettes)

    assert _ids(preset_tracks["Red"]) == ["t1", "t4"]
    assert _ids(preset_tracks["Black"]) == ["t2"]
    assert _ids(preset_tracks["Blue"]) == ["t2"]
    assert _ids(preset_tracks["White"]) == ["t3"]


# all presets are present, in the order of PRESETS, even with no tracks
def test_all_presets_present_in_order():
    tracks, palettes = _setup_data()

    counts, preset_tracks = _group_by_preset(tracks, palettes)

    assert list(counts) == list(PRESETS)
    assert list(preset_tracks) == list(PRESETS)


# a track without a palette belongs to no preset
def test_missing_palette_has_no_preset():
    tracks, palettes = _setup_data()

    _, preset_tracks = _group_by_preset(tracks, palettes)

    for track_list in preset_tracks.values():
        assert "t5" not in _ids(track_list)


# one point per track with a palette, in playlist order
def test_palette_points():
    tracks, palettes = _setup_data()

    points = _palette_points(tracks, palettes)

    assert len(points) == 4
    hues = [hue for hue, _ in points]
    saturations = [saturation for _, saturation in points]
    assert hues == pytest.approx([0, 231, 0, 0], abs=1)
    assert saturations == pytest.approx([0.86, 0.86, 0.0, 0.86], abs=0.01)


# the black cover with a blue logo is drawn with its accent, not its dominant color
def test_palette_point_uses_accent():
    tracks, palettes = _setup_data()

    hue, saturation = _palette_points(tracks, palettes)[1]

    assert hue == pytest.approx(231, abs=1)
    assert saturation > 0.5


def _fake_download(url):
    """Stands in for download_image: the URL says what happens."""
    if url == "blue":
        return Image.new("RGB", (300, 300), (0, 0, 255))
    if url == "red":
        return Image.new("RGB", (300, 300), (255, 0, 0))
    if url == "offline":
        raise requests.ConnectionError("offline")
    # any other url: a file that is not an image
    raise UnidentifiedImageError("broken")


def _cover_tracks():
    """Five tracks on four albums: two good covers, one offline, one broken."""
    return [
        _track("t1", "a1", "blue"),
        _track("t2", "a2", "red"),
        _track("t3", "a1", "blue"),  # same album as t1
        _track("t4", "a3", "offline"),
        _track("t5", "a4", "broken"),
    ]


# failed covers are left out, without stopping the analysis
def test_analyze_covers_skips_failed_covers(monkeypatch):
    monkeypatch.setattr(analysis, "download_image", _fake_download)

    palettes = _analyze_covers(_cover_tracks())

    assert sorted(palettes) == ["a1", "a2"]
    assert palettes["a1"].dominant.rgb == (0, 0, 255)
    assert palettes["a2"].dominant.rgb == (255, 0, 0)


# tracks of the same album share one download
def test_analyze_covers_downloads_each_album_once(monkeypatch):
    urls = []

    def counting_download(url):
        urls.append(url)
        return _fake_download(url)

    monkeypatch.setattr(analysis, "download_image", counting_download)

    _analyze_covers(_cover_tracks())

    assert sorted(urls) == ["blue", "broken", "offline", "red"]


# progress is reported once per album, counting up to the total
def test_analyze_covers_reports_progress(monkeypatch):
    monkeypatch.setattr(analysis, "download_image", _fake_download)
    calls = []

    _analyze_covers(
        _cover_tracks(), on_progress=lambda done, total: calls.append((done, total))
    )

    assert calls == [(1, 4), (2, 4), (3, 4), (4, 4)]


# an empty playlist needs no downloads
def test_analyze_covers_empty():
    assert not _analyze_covers([])


class _FakeClient:
    """Stands in for SpotifyClient; remembers which tracks were asked for."""

    def __init__(self, tracks):
        self.tracks = tracks
        self.calls = []

    def liked_tracks(self):
        """Tracks of Liked Songs."""
        self.calls.append(LIKED_SONGS_ID)
        return self.tracks

    def playlist_tracks(self, playlist_id):
        """Tracks of a playlist."""
        self.calls.append(playlist_id)
        return self.tracks


def _playlist(playlist_id):
    """Playlist for tests; only the id matters to the analysis."""
    return Playlist(
        id=playlist_id,
        name="Test mix",
        owner_id="me",
        collaborative=False,
        track_count=5,
        image_url=None,
        snapshot_id="s1",
    )


# a normal playlist is read with playlist_tracks
def test_analyze_reads_playlist_tracks(monkeypatch):
    monkeypatch.setattr(analysis, "download_image", _fake_download)
    client = _FakeClient(_cover_tracks())

    analyze(client, _playlist("p1"), connect(":memory:"))

    assert client.calls == ["p1"]


# Liked Songs is not a real playlist, so it has its own call
def test_analyze_reads_liked_songs(monkeypatch):
    monkeypatch.setattr(analysis, "download_image", _fake_download)
    client = _FakeClient(_cover_tracks())

    analyze(client, _playlist(LIKED_SONGS_ID), connect(":memory:"))

    assert client.calls == [LIKED_SONGS_ID]


# the result holds everything the tabs need
def test_analyze_result(monkeypatch):
    monkeypatch.setattr(analysis, "download_image", _fake_download)
    playlist = _playlist("p1")

    result = analyze(_FakeClient(_cover_tracks()), playlist, connect(":memory:"))

    assert result.source == playlist
    assert _ids(result.tracks) == ["t1", "t2", "t3", "t4", "t5"]
    assert sorted(result.palettes) == ["a1", "a2"]
    # t1 and t3 share the blue album
    assert result.preset_counts["Blue"] == 2
    assert result.preset_counts["Red"] == 1
    # one point per track with a palette: t1, t2, t3
    assert len(result.palette_points) == 3


# the first analysis downloads every album and reports progress for each
def test_analyze_first_run_progress(monkeypatch):
    monkeypatch.setattr(analysis, "download_image", _fake_download)
    calls = []

    analyze(
        _FakeClient(_cover_tracks()),
        _playlist("p1"),
        connect(":memory:"),
        on_progress=lambda done, total: calls.append((done, total)),
    )

    assert calls == [(1, 4), (2, 4), (3, 4), (4, 4)]


# only the palettes that were found are saved; failed covers are not
def test_analyze_saves_only_found_palettes(monkeypatch):
    monkeypatch.setattr(analysis, "download_image", _fake_download)
    conn = connect(":memory:")

    analyze(_FakeClient(_cover_tracks()), _playlist("p1"), conn)

    assert conn.execute("SELECT COUNT(*) FROM albums").fetchone()[0] == 2


# the second analysis takes the palettes from the cache and retries failed covers
def test_analyze_uses_cache_on_second_run(monkeypatch):
    urls = []

    def counting_download(url):
        urls.append(url)
        return _fake_download(url)

    monkeypatch.setattr(analysis, "download_image", counting_download)
    conn = connect(":memory:")
    client = _FakeClient(_cover_tracks())
    first = analyze(client, _playlist("p1"), conn)

    urls.clear()
    calls = []
    second = analyze(
        client,
        _playlist("p1"),
        conn,
        on_progress=lambda done, total: calls.append((done, total)),
    )

    assert sorted(urls) == ["broken", "offline"]
    assert calls == [(1, 2), (2, 2)]
    assert second.palettes == first.palettes
