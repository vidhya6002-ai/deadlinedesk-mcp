# 📅 DeadlineDesk MCP
![Tests](https://github.com/vidhya6002-ai/deadlinedesk-mcp/actions/workflows/tests.yml/badge.svg)

An MCP (Model Context Protocol) server that lets AI assistants like Claude
manage your academic deadlines through natural conversation.

> "Add AI assignment 3, due Dec 22" → saved.
> "What's due this week?" → instant list.

https://github.com/user-attachments/assets/a9a2eac6-5fef-4034-aa88-281edb9a7051
>
> 

## Features
- ➕ Add deadlines with input validation (date format, no past dates, no empty titles)
- 📋 List upcoming deadlines within N days
- ✅ Mark deadlines as done
- 🗑️ Delete deadlines
- 🔌 Works with any MCP host (Claude Desktop, VS Code, Cursor)

## Tech Stack
Python 3.13 · MCP Python SDK v2 · SQLite

## MCP Tools
| Tool | Description |
|---|---|
| `add_deadline(title, course, due_date)` | Add a new deadline (YYYY-MM-DD) |
| `upcoming_deadlines(days)` | List pending deadlines due within N days |
| `mark_done(deadline_id)` | Mark a deadline as completed |
| `delete_deadline(deadline_id)` | Delete a deadline |

## Setup
```bash
python -m venv .venv
.venv\Scripts\activate
pip install "mcp[cli]"
mcp dev server.py      # test in MCP Inspector
```

### Connect to Claude Desktop
Add to `claude_desktop_config.json`:
```json
{
  "mcpServers": {
    "DeadlineDesk": {
      "command": "C:\\path\\to\\.venv\\Scripts\\python.exe",
      "args": ["C:\\path\\to\\server.py"]
    }
  }
}
```

## Roadmap
- [x] Week 1: MCP server with CRUD tools
- [ ] Week 2: Auto-extract deadlines from emails & syllabus PDFs
- [ ] Week 3: ML model to predict effort & prioritise tasks
- [ ] Week 4: RAG over course documents
