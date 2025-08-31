import sqlite3
from contextlib import closing
from whisperwallet.core.config import DB_PATH
from whisperwallet.core.logging import init_db
from rich.console import Console

console = Console()

def get_latest_logs(limit=10):
    init_db()
    with sqlite3.connect(DB_PATH) as conn, closing(conn.cursor()) as cur:
        cur.execute(
            """
            SELECT timestamp, event, details
            FROM logs
            ORDER BY datetime(timestamp) DESC
            LIMIT ?
            """,
            (limit,),
        )
        return cur.fetchall()

def display_logs(limit=10):
    rows = get_latest_logs(limit)
    if not rows:
        console.print("\n[dim]No logs yet.[/]\n")
        return
    console.print("\n[bold blue]📜 Latest Logs[/]")
    console.print("-" * 60)
    for ts, event, details in rows:
        console.print(f"[{ts}] {event} → {details}")
    console.print("-" * 60)

