import sqlite3
from datetime import date, timedelta
from pathlib import Path
from mcp.server import MCPServer
from extractor import extract_deadlines
from extractor import extract_deadlines, pdf_to_text

DB = Path(__file__).parent / "deadlines.db"   # always next to server.py
mcp = MCPServer("DeadlineDesk")


def get_conn():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


# Create the table once, if it doesn't exist yet
def init_db():
    """Create the table if it doesn't exist yet."""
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


init_db()


# ───────────── TOOLS (Do) ─────────────

@mcp.tool()
def add_deadline(title: str, course: str, due_date: str) -> str:
    """Add a deadline. due_date must be YYYY-MM-DD and not in the past."""
    title = title.strip()
    if not title:
        return "Error: title cannot be empty"

    try:
        due = date.fromisoformat(due_date)
    except ValueError:
        return f"Error: '{due_date}' is not a valid date. Use YYYY-MM-DD, e.g. 2026-12-18"

    if due < date.today():
        return f"Error: {due_date} is in the past"

    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO deadlines (title, course, due_date) VALUES (?, ?, ?)",
            (title, course.strip(), due.isoformat()),
        )
    return f"Added #{cur.lastrowid}: {title} ({course}) due {due}"


@mcp.tool()
def upcoming_deadlines(days: int = 7) -> list[dict]:
    """List pending deadlines due within the next `days` days, soonest first."""
    limit = (date.today() + timedelta(days=days)).isoformat()
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, title, course, due_date FROM deadlines "
            "WHERE done = 0 AND due_date <= ? ORDER BY due_date",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


@mcp.tool()
def mark_done(deadline_id: int) -> str:
    """Mark a deadline as completed using its id."""
    with get_conn() as conn:
        cur = conn.execute(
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
        cur = conn.execute(
            "DELETE FROM deadlines WHERE id = ?",
            (deadline_id,),
        )
    if cur.rowcount == 0:
        return f"No deadline found with id #{deadline_id}"
    return f"Deleted deadline #{deadline_id} 🗑️"


# ───────────── RESOURCES (Read) ─────────────

@mcp.resource("deadlines://course/{code}")
def course_deadlines(code: str) -> str:
    """All pending deadlines for one course, e.g. deadlines://course/22AIE205"""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, title, due_date FROM deadlines "
            "WHERE course = ? AND done = 0 ORDER BY due_date",
            (code,),
        ).fetchall()
    if not rows:
        return f"No pending deadlines for {code}."
    return "\n".join(f"#{r['id']} {r['title']} (due {r['due_date']})" for r in rows)


@mcp.resource("deadlines://all")
def all_deadlines() -> str:
    """Every pending deadline across all courses, soonest first."""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, title, course, due_date FROM deadlines "
            "WHERE done = 0 ORDER BY due_date"
        ).fetchall()
    if not rows:
        return "No pending deadlines. 🎉"
    return "\n".join(
        f"#{r['id']} {r['title']} [{r['course']}] (due {r['due_date']})" for r in rows
    )


# ───────────── PROMPTS (Ask) ─────────────

@mcp.prompt()
def weekly_plan(hours_per_day: int = 3) -> str:
    """Build a 7-day study plan from my upcoming deadlines."""
    return (
        "Call the upcoming_deadlines tool with days=7. "
        f"Then make a day-by-day study plan for the next 7 days. "
        f"I can study {hours_per_day} hours per day. "
        "Rules: earliest deadline first, split big tasks across days, "
        "finish each task one day before it's due. Show it as a table."
    )

@mcp.prompt()
def import_deadlines(text: str) -> str:
    """Import deadlines from a pasted email or message."""
    return (
        "Call the extract_deadlines_from_text tool with the text below. "
        "Show me the extracted deadlines as a table, ask me to confirm, "
        "then call add_deadline for each one I approve.\n\n"
        f"Text:\n{text}"
    )
    
@mcp.prompt()
def import_syllabus(pdf_path: str) -> str:
    """Import all deadlines from a syllabus PDF."""
    return (
        f"Call the extract_deadlines_from_pdf tool with pdf_path='{pdf_path}'. "
        "Show me the deadlines as a table, flag any dates that were calculated "
        "rather than written explicitly, ask me to confirm, then call "
        "add_deadline for each one I approve."
    )

@mcp.tool()
def extract_deadlines_from_text(text: str) -> list[dict]:
    """ALWAYS use this tool when the user pastes an email, message, notice or
    any block of text containing deadlines. Do not extract dates yourself.
    Returns a PREVIEW only; nothing is saved. Show the list to the user,
    then call add_deadline for each one they confirm."""
    try:
        found = extract_deadlines(text)
    except Exception as e:
        return [{"error": f"Extraction failed: {e}"}]
    return [d.model_dump() for d in found]

@mcp.tool()
def extract_deadlines_from_pdf(pdf_path: str) -> list[dict]:
    """ALWAYS use this tool when the user gives a path to a syllabus, notice
    or schedule PDF on this computer. pdf_path is the full path to the file.
    Returns a PREVIEW only; nothing is saved. Show the list to the user,
    then call add_deadline for each one they confirm."""
    path = Path(pdf_path.strip().strip('"'))   # Windows "Copy as path" adds quotes

    if path.suffix.lower() != ".pdf":
        return [{"error": "Please give a path to a .pdf file."}]
    if not path.exists():
        return [{"error": f"File not found: {path}"}]

    text = pdf_to_text(str(path))
    if not text.strip():
        return [{"error": "No text found. This PDF may be a scanned image."}]

    try:
        found = extract_deadlines(text[:100_000])   # cap very long PDFs
    except Exception as e:
        return [{"error": f"Extraction failed: {e}"}]
    return [d.model_dump() for d in found]

if __name__ == "__main__":
    mcp.run()