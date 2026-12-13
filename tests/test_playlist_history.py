import pytest

from src.storage.database import connect
from src.storage.playlist_history import (
    delete_order,
    find_generated,
    last_original_order,
    save_generated,
    save_original_order,
)


@pytest.fixture(name="conn")
def fixture_conn():
    """A fresh in-memory database for each test."""
    return connect(":memory:")


# generated playlists


def test_find_generated_returns_none_when_missing(conn):
    assert find_generated(conn, "liked", "preset:red") is None


def test_save_and_find_generated(conn):
    save_generated(conn, "liked", "preset:red", "p1")
    assert find_generated(conn, "liked", "preset:red") == "p1"
    assert find_generated(conn, "liked", "preset:blue") is None


def test_save_generated_again_replaces_the_playlist(conn):
    save_generated(conn, "liked", "preset:red", "p1")
    save_generated(conn, "liked", "preset:red", "p2")
    assert find_generated(conn, "liked", "preset:red") == "p2"


# original orders


def test_last_original_order_returns_none_when_missing(conn):
    assert last_original_order(conn, "p9") is None


def test_saved_order_keeps_nulls_and_duplicates(conn):
    uris = ["spotify:track:a", None, "spotify:track:a"]
    save_original_order(conn, "p9", uris, "snap1")
    order = last_original_order(conn, "p9")
    assert order.uris == tuple(uris)
    assert order.snapshot_id == "snap1"


def test_undo_works_like_a_stack(conn):
    save_original_order(conn, "p9", ["a", "b"], "snap1")
    save_original_order(conn, "p9", ["b", "a"], "snap2")

    latest = last_original_order(conn, "p9")
    assert latest.uris == ("b", "a")

    delete_order(conn, latest.id)
    assert last_original_order(conn, "p9").uris == ("a", "b")


def test_orders_are_kept_per_playlist(conn):
    save_original_order(conn, "p1", ["a"], "s1")
    save_original_order(conn, "p2", ["b"], "s2")
    assert last_original_order(conn, "p1").uris == ("a",)
