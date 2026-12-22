"""Palette cache: each album cover is analyzed only once."""

import json
import sqlite3

from src.colors.extraction import Palette
from src.spotify.models import Track


def get_palettes(
    conn: sqlite3.Connection, tracks: list[Track], method: str
) -> dict[str, Palette]:
    """Cached palettes of the tracks' albums, by album_id.

    A palette is used only if the cover URL and the extraction method are the
    same as when it was saved. Albums missing from the result need analysis.
    """
    wanted = {track.album_id: track.image_url for track in tracks}
    rows = conn.execute(
        "SELECT album_id, image_url, palette FROM albums WHERE method = ?",
        (method,),
    )
    palettes = {}
    for row in rows:
        album_id = row["album_id"]
        if wanted.get(album_id) == row["image_url"]:
            palettes[album_id] = Palette.from_dict(json.loads(row["palette"]))
    return palettes


def save_palettes(
    conn: sqlite3.Connection,
    tracks: list[Track],
    palettes: dict[str, Palette],
    method: str,
) -> None:
    """Save the palettes of the tracks' albums in one transaction."""
    image_urls = {track.album_id: track.image_url for track in tracks}
    rows = [
        (album_id, image_urls[album_id], json.dumps(palette.to_dict()), method)
        for album_id, palette in palettes.items()
    ]
    conn.executemany(
        "INSERT INTO albums (album_id, image_url, palette, method) "
        "VALUES (?, ?, ?, ?) "
        "ON CONFLICT (album_id) DO UPDATE SET "
        "image_url = excluded.image_url, palette = excluded.palette, "
        "method = excluded.method, created_at = CURRENT_TIMESTAMP",
        rows,
    )
    conn.commit()
