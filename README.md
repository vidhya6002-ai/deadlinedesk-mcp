# 📅 DeadlineDesk MCP
![Tests](https://github.com/vidhya6002-ai/deadlinedesk-mcp/actions/workflows/tests.yml/badge.svg)

An MCP (Model Context Protocol) server that lets AI assistants like Claude
manage your academic deadlines through natural conversation.

> "Add AI assignment 3, due Dec 22" → saved.
> "Make my weekly study plan" → a day-by-day schedule built from your deadlines.

https://github.com/user-attachments/assets/a9a2eac6-5fef-4034-aa88-281edb9a7051

## Features
- ➕ Add deadlines with input validation (date format, no past dates, no empty titles)
- 📋 List upcoming deadlines within N days
- ✅ Mark deadlines done · 🗑️ Delete deadlines
- 📚 Read deadlines per course as MCP resources
- 🗓️ One-click weekly study plan prompt
- 🔌 Works with any MCP host (Claude Desktop, VS Code, Cursor)

## Tech Stack
Python 3.13 · MCP Python SDK v2 · SQLite · pytest · GitHub Actions

## MCP Capabilities
| Type | Name | What it does |
|---|---|---|
| Tool | `add_deadline(title, course, due_date)` | Add a deadline (YYYY-MM-DD) |
| Tool | `upcoming_deadlines(days)` | Pending deadlines due within N days |
| Tool | `mark_done(deadline_id)` | Mark a deadline completed |
| Tool | `delete_deadline(deadline_id)` | Delete a deadline |
| Resource | `deadlines://all` | All pending deadlines |
| Resource | `deadlines://course/{code}` | Pending deadlines for one course |
| Prompt | `weekly_plan(hours_per_day)` | 7-day study plan from upcoming deadlines |

## Setup
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
mcp dev server.py      # test in MCP Inspector
```

### Connect to Claude Desktop
Settings → Developer → Edit Config, then add:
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
Fully restart Claude Desktop afterwards.

## Testing
```bash
pytest -v
```
9 tests cover every tool, input validation, resources and prompts. Each test runs
against its own temporary database, and all tests run automatically on every push
via GitHub Actions.

## Evaluation
The extractor is scored on two hand-labelled sets with explicit labeling rules:
- `eval_set.json` (12 cases): relative dates, cancelled/postponed items, year rollover, Hinglish
- `eval_hard.json` (10 cases): DD/MM dates, forwarded threads, signatures, past deadlines,
  date ranges, vague dates (hallucination check)

| Model | Precision | Recall | F1 | Eval time (12 cases) |
|---|---|---|---|---|
| gemini-3.8-flash | 100% | 100% | 100% | 677s |
| **gemini-3.5-flash-lite** (current) | 100% | 100% | 100% | 20s |

Switched to Flash-Lite: equal accuracy at ~34× lower latency.
Both eval sets score 100% F1 with Flash-Lite.
Results were stable across 3 repeated runs of the hard set (no flaky cases).

Run it yourself: `python run_eval.py` or `python run_eval.py eval_hard.json`

## Roadmap
- [x] Week 1: MCP server with tools, resources, prompts, tests and CI
- [x] Week 2: Auto-extract deadlines from emails & syllabus PDFs (Gemini, evaluated at 100% F1)
- [ ] Week 3: ML model to predict effort & prioritise tasks
- [ ] Week 4: RAG over course documents