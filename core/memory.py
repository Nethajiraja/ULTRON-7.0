
import sqlite3

from core.paths import get_data_dir

DB_PATH = get_data_dir() / "ultron.db"


def initialize_database():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)


def save_message(role, message):
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute(
            "INSERT INTO conversations (role, message) VALUES (?, ?)",
            (role, message)
        )


def load_history(limit=20):
    with sqlite3.connect(DB_PATH) as connection:
        rows = connection.execute(
            """
            SELECT role, message
            FROM conversations
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,)
        ).fetchall()

    return [
        {"role": role, "content": message}
        for role, message in reversed(rows)
    ]


def clear_history():
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("DELETE FROM conversations")
