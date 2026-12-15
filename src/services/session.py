"""Session actions that touch several packages."""

import sqlite3

from src.spotify.auth import forget_token
from src.storage.database import clear_local_data


def log_out(conn: sqlite3.Connection) -> None:
    """Delete all saved data, then the login token."""
    clear_local_data(conn)  # data first: if this fails, the user stays logged in
    forget_token()
