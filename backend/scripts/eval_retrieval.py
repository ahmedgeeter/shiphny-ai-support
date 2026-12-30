"""
Score knowledge base search on labelled questions, without a database or API key.

Usage, from the backend folder: python scripts/eval_retrieval.py
"""

import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

import app.models  # noqa: F401  (registers every model)
from app.db.kb_articles import ARTICLES
from app.models.knowledge_base import KnowledgeBaseArticle
from app.services.tools.kb_tools import rank_articles

QUESTIONS = BACKEND / "tests" / "kb_queries.json"


def evaluate() -> dict[str, dict]:
    """Per language: how often the labelled article is first or in the top 3."""
    articles = [KnowledgeBaseArticle(**article) for article in ARTICLES]
    language = {a["title"]: a["language"].name.capitalize() for a in ARTICLES}
    scores: dict[str, dict] = {}
    for item in json.loads(QUESTIONS.read_text(encoding="utf-8")):
        found = [a.title for a in rank_articles(articles, item["query"])[:3]]
        row = scores.setdefault(
            language[item["title"]], {"total": 0, "top1": 0, "top3": 0, "missed": []}
        )
        row["total"] += 1
        row["top1"] += found[:1] == [item["title"]]
        row["top3"] += item["title"] in found
        if found[:1] != [item["title"]]:
            row["missed"].append((item["query"], found))
    return scores


if __name__ == "__main__":
    for name, row in evaluate().items():
        print(f"{name}: top1 {row['top1']}/{row['total']}, top3 {row['top3']}/{row['total']}")
        for query, found in row["missed"]:
            print(f"  not first: {query} -> {found}")
