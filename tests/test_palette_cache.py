import pytest

from src.colors.extraction import Palette, PaletteColor
from src.spotify.models import Track
from src.storage.database import connect
from src.storage.palette_cache import get_palettes, save_palettes

RED = PaletteColor(rgb=(212, 63, 58), lab=(50.1, 60.2, 40.3), share=0.7)
BLUE = PaletteColor(rgb=(30, 60, 200), lab=(30.5, 40.1, -80.2), share=1.0)


def make_track(track_id="t1", album_id="a1", image_url="https://i.scdn.co/a1"):
    """A Track with only the fields the cache uses set on purpose."""
    return Track(
        id=track_id,
        uri=f"spotify:track:{track_id}",
        name="Song",
        artists=("Artist",),
        album_id=album_id,
        album_name="Album",
        image_url=image_url,
    )


@pytest.fixture(name="conn")
def fixture_conn():
    """A fresh in-memory database for each test."""
    return connect(":memory:")


def test_empty_cache(conn):
    assert not get_palettes(conn, [make_track()], "kmeans-v1")


def test_saved_palette_is_read_back_identical(conn):
    palette = Palette(colors=(RED, BLUE), accent=RED)
    save_palettes(conn, [make_track()], {"a1": palette}, "kmeans-v1")
    assert get_palettes(conn, [make_track()], "kmeans-v1") == {"a1": palette}


def test_tracks_of_the_same_album_share_one_palette(conn):
    tracks = [make_track("t1"), make_track("t2")]
    save_palettes(conn, tracks, {"a1": Palette(colors=(RED,))}, "kmeans-v1")
    assert list(get_palettes(conn, tracks, "kmeans-v1")) == ["a1"]


def test_changed_cover_is_not_used(conn):
    save_palettes(conn, [make_track()], {"a1": Palette(colors=(RED,))}, "kmeans-v1")
    new_cover = make_track(image_url="https://i.scdn.co/new")
    assert not get_palettes(conn, [new_cover], "kmeans-v1")


def test_other_method_is_not_used(conn):
    save_palettes(conn, [make_track()], {"a1": Palette(colors=(RED,))}, "kmeans-v1")
    assert not get_palettes(conn, [make_track()], "kmeans-v2")


def test_saving_again_replaces_the_palette(conn):
    save_palettes(conn, [make_track()], {"a1": Palette(colors=(RED,))}, "kmeans-v1")
    blue = Palette(colors=(BLUE,))
    save_palettes(conn, [make_track()], {"a1": blue}, "kmeans-v2")
    assert get_palettes(conn, [make_track()], "kmeans-v2") == {"a1": blue}
    count = conn.execute("SELECT COUNT(*) FROM albums").fetchone()[0]
    assert count == 1


def test_only_requested_albums_are_returned(conn):
    tracks = [make_track("t1", "a1"), make_track("t2", "a2", "https://i.scdn.co/a2")]
    palettes = {"a1": Palette(colors=(RED,)), "a2": Palette(colors=(BLUE,))}
    save_palettes(conn, tracks, palettes, "kmeans-v1")
    assert list(get_palettes(conn, tracks[:1], "kmeans-v1")) == ["a1"]
