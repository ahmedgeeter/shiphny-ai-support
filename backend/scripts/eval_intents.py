"""
Score keyword intent detection, which picks the canned reply when no model answers.

Usage, from the backend folder: python scripts/eval_intents.py

Keywords were chosen by looking at the "tuning" questions only. Do not add keywords
to fix a "held_out" question: that split shows how the list does on unseen wording.
"""

import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from app.services.fallback_responses import detect_intent

QUESTIONS = BACKEND / "tests" / "intent_queries.json"


def evaluate() -> dict[str, dict]:
    """Per split: how many questions get the labelled intent, and the wrong ones."""
    scores: dict[str, dict] = {}
    for item in json.loads(QUESTIONS.read_text(encoding="utf-8")):
        row = scores.setdefault(item["split"], {"total": 0, "correct": 0, "wrong": []})
        found = detect_intent(item["query"])
        row["total"] += 1
        row["correct"] += found == item["intent"]
        if found != item["intent"]:
            row["wrong"].append((item["query"], item["intent"], found))
    return scores


if __name__ == "__main__":
    for split, row in evaluate().items():
        print(f"{split}: {row['correct']}/{row['total']}")
        for query, expected, found in row["wrong"]:
            print(f"  {query} -> {found}, expected {expected}")
