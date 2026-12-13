from src.storage.database import connect, clear_local_data

# connect


def table_names(conn) -> set[str]:
    """Names of all tables in the database."""
    rows = conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
    return {row["name"] for row in rows}


def test_connect_creates_tables():
    conn = connect(":memory:")
    expected = {"albums", "generated_playlists", "order_snapshots"}
    assert expected <= table_names(conn)


def test_connect_creates_folder_and_file(tmp_path):
    path = tmp_path / "sub" / "cache.db"
    connect(path).close()
    assert path.exists()


def test_connect_again_keeps_data(tmp_path):
    path = tmp_path / "cache.db"
    conn = connect(path)
    conn.execute(
        "INSERT INTO albums (album_id, image_url, palette, method) "
        "VALUES ('a1', 'https://i.scdn.co/x', '{}', 'kmeans')"
    )
    conn.commit()
    conn.close()

    count = connect(path).execute("SELECT COUNT(*) FROM albums").fetchone()[0]
    assert count == 1


# clear_local_data


def fill_all_tables(conn) -> None:
    """Insert one row in every table."""
    conn.execute(
        "INSERT INTO albums (album_id, image_url, palette, method) "
        "VALUES ('a1', 'https://i.scdn.co/x', '{}', 'kmeans')"
    )
    conn.execute(
        "INSERT INTO generated_playlists (source_id, color_key, spotify_playlist_id) "
        "VALUES ('liked', 'preset:red', 'p1')"
    )
    conn.execute(
        "INSERT INTO order_snapshots (playlist_id, uris, snapshot_id) "
        "VALUES ('p9', '[]', 'snap1')"
    )
    conn.commit()


def row_count(conn, table) -> int:
    """Number of rows in a table."""
    return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def test_clear_local_data_empties_every_table():
    conn = connect(":memory:")
    fill_all_tables(conn)
    clear_local_data(conn)
    for table in ("albums", "generated_playlists", "order_snapshots"):
        assert row_count(conn, table) == 0


def test_tables_are_usable_after_clearing():
    conn = connect(":memory:")
    fill_all_tables(conn)
    clear_local_data(conn)
    fill_all_tables(conn)
    assert row_count(conn, "albums") == 1
