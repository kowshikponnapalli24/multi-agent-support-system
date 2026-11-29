import sqlite3
from contextlib import contextmanager
from app.config import DB_PATH

@contextmanager
def connect():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys=ON")
        yield conn
        conn.commit()
    finally:
        conn.close()

def init_db():
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS conversations (
            id TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
            role TEXT NOT NULL CHECK(role IN ('user','assistant')),
            content TEXT NOT NULL,
            agent TEXT,
            sources TEXT NOT NULL DEFAULT '[]',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE INDEX IF NOT EXISTS idx_messages_session ON messages(session_id, id);
        """)

def create_user(email: str, password_hash: str):
    with connect() as db:
        cur = db.execute("INSERT INTO users(email,password_hash) VALUES(?,?)", (email.lower(), password_hash))
        return {"id": cur.lastrowid, "email": email.lower()}

def get_user(email: str):
    with connect() as db:
        row = db.execute("SELECT * FROM users WHERE email=?", (email.lower(),)).fetchone()
        return dict(row) if row else None

def create_conversation(session_id: str, user_id: int):
    with connect() as db:
        db.execute("INSERT INTO conversations(id,user_id) VALUES(?,?)", (session_id, user_id))

def get_conversation(session_id: str, user_id: int):
    with connect() as db:
        row = db.execute("SELECT * FROM conversations WHERE id=? AND user_id=?", (session_id, user_id)).fetchone()
        return dict(row) if row else None

def add_message(session_id: str, role: str, content: str, agent=None, sources=None):
    import json
    with connect() as db:
        db.execute("INSERT INTO messages(session_id,role,content,agent,sources) VALUES(?,?,?,?,?)",
                   (session_id, role, content, agent, json.dumps(sources or [])))
        db.execute("UPDATE conversations SET updated_at=CURRENT_TIMESTAMP WHERE id=?", (session_id,))

def get_messages(session_id: str, limit: int = 30):
    import json
    with connect() as db:
        rows = db.execute("SELECT role,content,agent,sources,created_at FROM messages WHERE session_id=? ORDER BY id DESC LIMIT ?", (session_id, limit)).fetchall()
        rows = list(reversed(rows))
        return [{**dict(row), "sources": json.loads(row["sources"])} for row in rows]

def list_conversations(user_id: int):
    with connect() as db:
        rows = db.execute("SELECT c.id,c.created_at,c.updated_at,(SELECT content FROM messages m WHERE m.session_id=c.id ORDER BY m.id DESC LIMIT 1) AS last_message FROM conversations c WHERE c.user_id=? ORDER BY c.updated_at DESC", (user_id,)).fetchall()
        return [dict(row) for row in rows]
