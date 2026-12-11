import sqlite3
import json
import uuid
from pathlib import Path

DB_PATH = Path(__file__).parent / "chat_storage.db"


def _get_conn():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def _init_db():
    conn = _get_conn()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id TEXT PRIMARY KEY,
            created_at TEXT DEFAULT (datetime('now')),
            messages TEXT DEFAULT '[]'
        )
    """)
    conn.commit()
    conn.close()


_init_db()


def create_session():
    session_id = str(uuid.uuid4())
    conn = _get_conn()
    conn.execute("INSERT INTO sessions (id) VALUES (?)", (session_id,))
    conn.commit()
    conn.close()
    return session_id


def load_session(session_id):
    conn = _get_conn()
    row = conn.execute("SELECT messages FROM sessions WHERE id = ?", (session_id,)).fetchone()
    conn.close()
    if row is None:
        return None
    return {"messages": json.loads(row["messages"])}


def save_messages(session_id, messages):
    conn = _get_conn()
    conn.execute("UPDATE sessions SET messages = ? WHERE id = ?", (json.dumps(messages), session_id))
    conn.commit()
    conn.close()