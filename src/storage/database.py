"""SQLite connection and schema; the only module that opens the database."""

import sqlite3
from pathlib import Path

DB_PATH = Path("data/cache.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS albums (
    album_id   TEXT PRIMARY KEY,
    image_url  TEXT NOT NULL,
    palette    TEXT NOT NULL,  -- Palette as JSON
    method     TEXT NOT NULL,  -- extraction method, e.g. "kmeans-v1"
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS generated_playlists (
    source_id           TEXT NOT NULL,  -- "liked" or a playlist id
    color_key           TEXT NOT NULL,  -- e.g. "preset:red"
    spotify_playlist_id TEXT NOT NULL,
    created_at          TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (source_id, color_key)
);

CREATE TABLE IF NOT EXISTS order_snapshots (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    playlist_id TEXT NOT NULL,
    uris        TEXT NOT NULL,  -- original order as a JSON list
    snapshot_id TEXT NOT NULL,
    created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""

TABLES = ("albums", "generated_playlists", "order_snapshots")


def connect(path: str | Path = DB_PATH) -> sqlite3.Connection:
    """Open the database, creating the file and the tables if needed."""
    if str(path) != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    init_schema(conn)
    return conn


def init_schema(conn: sqlite3.Connection) -> None:
    """Create the tables if they do not exist."""
    conn.executescript(SCHEMA)
    conn.commit()


def clear_local_data(conn: sqlite3.Connection) -> None:
    """Delete all saved data (used on log out); the tables stay in place."""
    for table in TABLES:
        conn.execute(f"DELETE FROM {table}")  # fixed names, not user input
    conn.commit()
    conn.execute("VACUUM")  # rewrite the file so deleted rows are really gone
