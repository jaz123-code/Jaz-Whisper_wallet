import sqlite3
from whisperwallet.core.config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    event     TEXT NOT NULL,
    details   TEXT
);
"""

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(SCHEMA)
        conn.commit()

def log_event(event, details=""):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(SCHEMA)
        conn.execute(
            "INSERT INTO logs(timestamp, event, details) VALUES(datetime('now'), ?, ?)",
            (event, details),
        )
        conn.commit()

def log_detection(text, detection_type):
    details = f"Detected {detection_type} in clipboard content"
    log_event("Sensitive Data Detection", details)


