from src.spotify import auth


def test_forget_token_deletes_the_file(tmp_path, monkeypatch):
    token = tmp_path / ".cache"
    token.write_text("{}")
    monkeypatch.setattr(auth, "TOKEN_CACHE", token)

    auth.forget_token()

    assert not token.exists()


def test_forget_token_without_a_file(tmp_path, monkeypatch):
    monkeypatch.setattr(auth, "TOKEN_CACHE", tmp_path / ".cache")
    auth.forget_token()  # must not raise
