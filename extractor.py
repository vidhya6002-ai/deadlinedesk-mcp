from datetime import date
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from google import genai
from pydantic import BaseModel, Field
from pypdf import PdfReader

# Load GEMINI_API_KEY from the .env file next to this script
load_dotenv(Path(__file__).parent / ".env")

MODEL = "gemini-3.5-flash-lite"


# ───────────── 1. FORM: the shape we want back ─────────────

class ExtractedDeadline(BaseModel):
    title: str = Field(description="Short task name, e.g. 'Lab 4 report'")
    course: Optional[str] = Field(
        default=None, description="Course code or subject if mentioned, otherwise null"
    )
    due_date: str = Field(description="Due date in YYYY-MM-DD format")


class ExtractionResult(BaseModel):
    deadlines: list[ExtractedDeadline]


# ───────────── 2. FILL: ask Gemini to fill the form ─────────────

def pdf_to_text(path: str) -> str:
    """Pull all the text out of a PDF, page by page."""
    reader = PdfReader(path)
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def extract_deadlines(text: str, today: date | None = None) -> list[ExtractedDeadline]:
    """Turn messy text (email, message, notice) into a list of deadlines."""
    today = today or date.today()
    prompt = (
        f"Today is {today.isoformat()} ({today:%A}).\n"
        "Extract every task that has a due date from the message below.\n"
        "Convert relative dates like 'next Friday' or 'in 2 weeks' into "
        "YYYY-MM-DD using today's date.\n"
        "If there are no deadlines, return an empty list.\n\n"
        f"Message:\n{text}"
    )

    client = genai.Client()  # reads GEMINI_API_KEY automatically
    interaction = client.interactions.create(
        model=MODEL,
        input=prompt,
        response_format={
            "type": "text",
            "mime_type": "application/json",
            "schema": ExtractionResult.model_json_schema(),
        },
    )

    # ───────────── 3. CHECK: validate before trusting ─────────────
    return ExtractionResult.model_validate_json(interaction.output_text).deadlines


# Quick manual test: python extractor.py
if __name__ == "__main__":
    sample = """
    Hi all,
    Reminder: the Lab 4 report for 22AIE205 is due next Friday.
    Also, mid-sem project proposals must be submitted by 2nd January.
    The DSA quiz is postponed to Dec 19. No class tomorrow.
    - Prof. Rao
    """
    print("Running extraction...")
    results = extract_deadlines(sample)
    print(f"Found {len(results)} deadline(s):")
    for d in results:
        print(d)