"""History of generated playlists and of original orders (for Undo)."""

import json
import sqlite3
from dataclasses import dataclass


@dataclass(frozen=True)
class SavedOrder:
    """Order of a playlist saved before reordering it."""

    id: int
    playlist_id: str
    uris: tuple[str | None, ...]
    snapshot_id: str


def find_generated(
    conn: sqlite3.Connection, source_id: str, color_key: str
) -> str | None:
    """Id of the playlist generated earlier for this source and color, or None."""
    row = conn.execute(
        "SELECT spotify_playlist_id FROM generated_playlists "
        "WHERE source_id = ? AND color_key = ?",
        (source_id, color_key),
    ).fetchone()
    return row["spotify_playlist_id"] if row else None


def save_generated(
    conn: sqlite3.Connection, source_id: str, color_key: str, playlist_id: str
) -> None:
    """Remember the playlist generated for this source and color."""
    conn.execute(
        "INSERT INTO generated_playlists (source_id, color_key, spotify_playlist_id) "
        "VALUES (?, ?, ?) "
        "ON CONFLICT (source_id, color_key) DO UPDATE SET "
        "spotify_playlist_id = excluded.spotify_playlist_id, "
        "created_at = CURRENT_TIMESTAMP",
        (source_id, color_key, playlist_id),
    )
    conn.commit()


def save_original_order(
    conn: sqlite3.Connection,
    playlist_id: str,
    uris: list[str | None],
    snapshot_id: str,
) -> None:
    """Save the order of a playlist before reordering it."""
    conn.execute(
        "INSERT INTO order_snapshots (playlist_id, uris, snapshot_id) "
        "VALUES (?, ?, ?)",
        (playlist_id, json.dumps(list(uris)), snapshot_id),
    )
    conn.commit()


def last_original_order(
    conn: sqlite3.Connection, playlist_id: str
) -> SavedOrder | None:
    """The most recently saved order of a playlist, or None."""
    row = conn.execute(
        "SELECT id, playlist_id, uris, snapshot_id FROM order_snapshots "
        "WHERE playlist_id = ? ORDER BY id DESC LIMIT 1",
        (playlist_id,),
    ).fetchone()
    if row is None:
        return None
    return SavedOrder(
        id=row["id"],
        playlist_id=row["playlist_id"],
        uris=tuple(json.loads(row["uris"])),
        snapshot_id=row["snapshot_id"],
    )


def delete_order(conn: sqlite3.Connection, order_id: int) -> None:
    """Delete a saved order (after Undo has restored it)."""
    conn.execute("DELETE FROM order_snapshots WHERE id = ?", (order_id,))
    conn.commit()
