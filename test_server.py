from datetime import date, timedelta

import pytest
from mcp import Client

import server


def in_days(n: int) -> str:
    """Date n days from today as YYYY-MM-DD (keeps tests valid on any day)."""
    return (date.today() + timedelta(days=n)).isoformat()


def text(result) -> str:
    """Pull the text out of a tool result."""
    return result.content[0].text


# ───────────── Fixtures (setup that every test reuses) ─────────────

@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client(tmp_path, monkeypatch):
    # Point the server at a brand-new, empty test database
    monkeypatch.setattr(server, "DB", tmp_path / "test.db")
    server.init_db()
    # Connect to the server in memory (no Inspector, no Claude needed)
    async with Client(server.mcp, raise_exceptions=True) as c:
        yield c


# ───────────── Tool tests ─────────────

@pytest.mark.anyio
async def test_add_and_list(client):
    # Arrange + Act
    result = await client.call_tool(
        "add_deadline",
        {"title": "AI assignment", "course": "22AIE205", "due_date": in_days(3)},
    )
    # Assert
    assert "Added #1" in text(result)

    result = await client.call_tool("upcoming_deadlines", {"days": 7})
    items = result.structured_content["result"]
    assert len(items) == 1
    assert items[0]["title"] == "AI assignment"


@pytest.mark.anyio
@pytest.mark.parametrize(
    "title, due, expected_error",
    [
        ("   ", in_days(3), "title cannot be empty"),
        ("Quiz", "tomorrow", "not a valid date"),
        ("Quiz", in_days(-1), "in the past"),
    ],
)
async def test_add_rejects_bad_input(client, title, due, expected_error):
    result = await client.call_tool(
        "add_deadline", {"title": title, "course": "X", "due_date": due}
    )
    assert expected_error in text(result)


@pytest.mark.anyio
async def test_mark_done_hides_deadline(client):
    await client.call_tool(
        "add_deadline", {"title": "Lab record", "course": "DBMS", "due_date": in_days(2)}
    )
    result = await client.call_tool("mark_done", {"deadline_id": 1})
    assert "Marked #1 as done" in text(result)

    result = await client.call_tool("upcoming_deadlines", {"days": 7})
    assert result.structured_content["result"] == []


@pytest.mark.anyio
async def test_mark_done_missing_id(client):
    result = await client.call_tool("mark_done", {"deadline_id": 99})
    assert "No deadline found" in text(result)


@pytest.mark.anyio
async def test_delete(client):
    await client.call_tool(
        "add_deadline", {"title": "Old task", "course": "X", "due_date": in_days(5)}
    )
    result = await client.call_tool("delete_deadline", {"deadline_id": 1})
    assert "Deleted deadline #1" in text(result)


# ───────────── Resource + Prompt tests ─────────────

@pytest.mark.anyio
async def test_course_resource_filters_by_course(client):
    await client.call_tool(
        "add_deadline", {"title": "AI assignment", "course": "22AIE205", "due_date": in_days(3)}
    )
    await client.call_tool(
        "add_deadline", {"title": "Scifi essay", "course": "SCIFI", "due_date": in_days(4)}
    )
    result = await client.read_resource("deadlines://course/22AIE205")
    content = result.contents[0].text
    assert "AI assignment" in content
    assert "Scifi essay" not in content


@pytest.mark.anyio
async def test_weekly_plan_prompt(client):
    result = await client.get_prompt("weekly_plan", {"hours_per_day": "4"})
    assert "4 hours per day" in result.messages[0].content.text
    
@pytest.mark.anyio
async def test_extract_tool_returns_preview(client, monkeypatch):
    from extractor import ExtractedDeadline

    fake = [ExtractedDeadline(title="Lab 4 report", course="22AIE205", due_date=in_days(4))]
    # Replace the real Gemini call with a fake one
    monkeypatch.setattr(server, "extract_deadlines", lambda text: fake)

    result = await client.call_tool("extract_deadlines_from_text", {"text": "any email"})
    items = result.structured_content["result"]
    assert items[0]["title"] == "Lab 4 report"

    # Preview only: nothing should be saved
    result = await client.call_tool("upcoming_deadlines", {"days": 30})
    assert result.structured_content["result"] == []
    
@pytest.mark.anyio
async def test_pdf_tool_rejects_non_pdf(client):
    result = await client.call_tool("extract_deadlines_from_pdf", {"pdf_path": "notes.txt"})
    assert "error" in result.structured_content["result"][0]


@pytest.mark.anyio
async def test_pdf_tool_missing_file(client):
    result = await client.call_tool(
        "extract_deadlines_from_pdf", {"pdf_path": "does_not_exist.pdf"}
    )
    assert "File not found" in result.structured_content["result"][0]["error"]