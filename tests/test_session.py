from src.services.session import log_out
from src.spotify import auth
from src.storage.database import connect
from src.storage.playlist_history import find_generated, save_generated


def test_log_out_deletes_local_data_and_token(tmp_path, monkeypatch):
    token = tmp_path / ".cache"
    token.write_text("{}")
    monkeypatch.setattr(auth, "TOKEN_CACHE", token)
    conn = connect(":memory:")
    save_generated(conn, "liked", "preset:red", "p1")

    log_out(conn)

    assert find_generated(conn, "liked", "preset:red") is None
    assert not token.exists()
