import json
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor   # ← ADD THIS
from datetime import date
from pathlib import Path
import sys

from extractor import extract_deadlines

REFERENCE_DATE = date(2026, 12, 14)   # every answer in eval_set.json assumes this "today"
EVAL_FILE = Path(__file__).parent / (sys.argv[1] if len(sys.argv) > 1 else "eval_set.json")


def score_case(expected: list[str], predicted: list[str]) -> tuple[int, int, int]:
    """Compare dates. Returns (correct, junk, missed)."""
    exp, pred = Counter(expected), Counter(predicted)
    correct = sum((exp & pred).values())
    junk = sum(pred.values()) - correct
    missed = sum(exp.values()) - correct
    return correct, junk, missed


def run_case(case):
    """Run one case, retrying if we hit the rate limit."""
    for attempt in range(3):
        try:
            found = extract_deadlines(case["text"], today=REFERENCE_DATE)
            return case, [d.due_date for d in found], None
        except Exception as e:
            if "429" in str(e) and attempt < 2:      # rate limited: wait, then retry
                time.sleep(10 * (attempt + 1))
                continue
            return case, [], str(e)


def main():
    cases = json.loads(EVAL_FILE.read_text(encoding="utf-8"))
    start = time.perf_counter()

    # Run 4 cases at the same time instead of one by one
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(run_case, cases))

    total_correct = total_junk = total_missed = 0
    for case, predicted, error in results:
        if error:
            print(f"⚠️  {case['id']}: ERROR {error}")

        correct, junk, missed = score_case(case["expected"], predicted)
        total_correct += correct
        total_junk += junk
        total_missed += missed

        status = "✅" if junk == 0 and missed == 0 else "❌"
        print(f"{status} {case['id']:<12} expected={case['expected']}  got={predicted}")

    precision = total_correct / (total_correct + total_junk) if total_correct + total_junk else 1.0
    recall = total_correct / (total_correct + total_missed) if total_correct + total_missed else 1.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0

    print("\n──────── RESULTS ────────")
    print(f"Correct: {total_correct}   Junk: {total_junk}   Missed: {total_missed}")
    print(f"Precision: {precision:.0%}   Recall: {recall:.0%}   F1: {f1:.0%}")
    print(f"Time: {time.perf_counter() - start:.0f}s")
    
if __name__ == "__main__":
    main()