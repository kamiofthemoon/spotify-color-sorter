from src.storage.database import connect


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
