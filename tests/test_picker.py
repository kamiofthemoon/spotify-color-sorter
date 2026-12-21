from src.colors.conversion import rgb_to_lab
from src.colors.extraction import Palette, PaletteColor
from src.colors.picker import closest_tracks
from src.spotify.models import Track

RED = (255, 0, 0)


def _track(track_id, album_id):
    """Track for tests; only id and album_id matter to the picker."""
    return Track(
        id=track_id,
        uri=f"spotify:track:{track_id}",
        name=f"Track {track_id}",
        artists=("Test Artist",),
        album_id=album_id,
        album_name=f"Album {album_id}",
        image_url="https://example.com/cover.jpg",
    )


def _palette(*colors):
    """Palette from (rgb, share) pairs; lab is real, the distance uses it."""
    palette_colors = tuple(
        PaletteColor(rgb=rgb, lab=rgb_to_lab(rgb), share=share) for rgb, share in colors
    )
    return Palette(colors=palette_colors)


def _setup_data():
    """Four palettes and six tracks; distances to red are noted next to each."""
    palettes = {
        "red": _palette((RED, 1.0)),  # 0.0
        "white_red": _palette(((255, 255, 255), 0.7), (RED, 0.3)),  # 14.0
        "dark_red": _palette(((180, 0, 0), 1.0)),  # 15.85
        "blue": _palette(((0, 0, 255), 1.0)),  # 52.88
    }
    tracks = [
        _track("t1", "blue"),
        _track("t2", "dark_red"),
        _track("t3", "red"),
        _track("t4", "white_red"),
        _track("t5", "missing"),  # no palette
        _track("t6", "red"),  # same album as t3
    ]
    return tracks, palettes


# closest first; blue (52.88) is above the tolerance
def test_closest_tracks_orders_by_distance():
    tracks, palettes = _setup_data()

    res = closest_tracks(tracks, palettes, RED, 20)

    # 30% red on white (14.0) beats a fully dark red cover (15.85):
    # the share penalty and the hue difference are on the same ΔE scale
    assert [track.id for track in res] == ["t3", "t6", "t4", "t2"]


# tolerance 0 keeps only covers made entirely of the exact color
def test_closest_tracks_with_zero_tolerance():
    tracks, palettes = _setup_data()

    res = closest_tracks(tracks, palettes, RED, 0)

    assert [track.id for track in res] == ["t3", "t6"]


# the largest tolerance keeps every track that has a palette
def test_closest_tracks_with_large_tolerance():
    tracks, palettes = _setup_data()

    res = closest_tracks(tracks, palettes, RED, 100)

    assert [track.id for track in res] == ["t3", "t6", "t4", "t2", "t1"]


# with tolerance 100 nothing is too far, so t5 is missing only for its palette
def test_closest_tracks_skips_missing_palette():
    tracks, palettes = _setup_data()

    res_ids = [track.id for track in closest_tracks(tracks, palettes, RED, 100)]

    assert "t5" not in res_ids


# same album, same distance: the playlist order is kept
def test_closest_tracks_preserves_order_for_same_album():
    tracks, palettes = _setup_data()

    res_ids = [track.id for track in closest_tracks(tracks, palettes, RED, 20)]

    assert res_ids.index("t3") < res_ids.index("t6")
