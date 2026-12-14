import sqlite3
from datetime import date, timedelta
from mcp.server import MCPServer

DB = "deadlines.db"
mcp = MCPServer("DeadlineDesk")

def get_conn():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row   # lets you read rows like dicts
    return conn

# Create the table once, if it doesn't exist yet
with get_conn() as conn:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS deadlines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            course TEXT,
            due_date TEXT NOT NULL,
            done INTEGER DEFAULT 0
        )
    """)

@mcp.tool()
def add_deadline(title: str, course: str, due_date: str) -> str:
    """Add a deadline. due_date must be YYYY-MM-DD."""
    date.fromisoformat(due_date)  # raises an error if the date is invalid
    with get_conn() as conn:
        cur = conn.execute(                                    # C = INSERT
            "INSERT INTO deadlines (title, course, due_date) VALUES (?, ?, ?)",
            (title, course, due_date),
        )
    return f"Added #{cur.lastrowid}: {title} ({course}) due {due_date}"

@mcp.tool()
def upcoming_deadlines(days: int = 7) -> list[dict]:
    """List pending deadlines due within the next `days` days, soonest first."""
    limit = (date.today() + timedelta(days=days)).isoformat()
    with get_conn() as conn:
        rows = conn.execute(                                   # R = SELECT
            "SELECT id, title, course, due_date FROM deadlines "
            "WHERE done = 0 AND due_date <= ? ORDER BY due_date",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]

@mcp.tool()
def mark_done(deadline_id: int) -> str:
    """Mark a deadline as completed using its id."""
    with get_conn() as conn:
        cur = conn.execute(                                    # U = UPDATE
            "UPDATE deadlines SET done = 1 WHERE id = ?",
            (deadline_id,),
        )
    if cur.rowcount == 0:
        return f"No deadline found with id #{deadline_id}"
    return f"Marked #{deadline_id} as done ✅"


@mcp.tool()
def delete_deadline(deadline_id: int) -> str:
    """Permanently delete a deadline using its id."""
    with get_conn() as conn:
        cur = conn.execute(                                    # D = DELETE
            "DELETE FROM deadlines WHERE id = ?",
            (deadline_id,),
        )
    if cur.rowcount == 0:
        return f"No deadline found with id #{deadline_id}"
    return f"Deleted deadline #{deadline_id} 🗑️"