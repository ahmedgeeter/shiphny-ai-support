import logging
import re
from collections.abc import Sequence

from langchain_core.tools import tool
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.db.database import AsyncSessionLocal
from app.models.knowledge_base import KnowledgeBaseArticle
from app.services.tools.errors import TOOL_ERROR

logger = logging.getLogger(__name__)

_DIACRITICS = re.compile("[\u064b-\u0652\u0640]")  # short vowels and tatweel
_LETTER_VARIANTS = str.maketrans("أإآىة", "ااايه")


def normalize(text: str) -> str:
    """Lowercase and unify Arabic spellings, so "الشحنه" matches "الشحنة"."""
    return _DIACRITICS.sub("", text.lower()).translate(_LETTER_VARIANTS)


def rank_articles(
    articles: Sequence[KnowledgeBaseArticle], query: str
) -> list[KnowledgeBaseArticle]:
    """
    Articles that share a word with the query, best match first. A word counts more
    in the title or keywords than in the body, and less when many articles contain
    it, such as "shipping".
    """
    query = normalize(query)
    words = {w for w in re.findall(r"\w+", query) if len(w) > 2} or {query.strip()}
    headings = [normalize(f"{a.title} {a.keywords or ''}") for a in articles]
    bodies = [normalize(a.content) for a in articles]
    scores = [0.0] * len(articles)
    for word in words:
        points = [3 * (word in h) + (word in b) for h, b in zip(headings, bodies)]
        found_in = sum(p > 0 for p in points)
        if found_in:
            scores = [s + p / found_in for s, p in zip(scores, points)]
    order = sorted(range(len(articles)), key=lambda i: scores[i], reverse=True)
    return [articles[i] for i in order if scores[i] > 0]


class SearchKBArgs(BaseModel):
    query: str = Field(description="The search query or keywords to look for in the knowledge base.")

@tool(args_schema=SearchKBArgs)
async def search_knowledge_base(query: str) -> str:
    """
    Search the company knowledge base (FAQ, policies, shipping rates, etc.) 
    Use this tool whenever the customer asks a general question about the service, 
    such as shipping rates, return policy, forbidden items, or contact info.
    """
    try:
        async with AsyncSessionLocal() as session:
            # Matching runs in Python because SQL ILIKE cannot unify Arabic spellings.
            result = await session.execute(
                select(KnowledgeBaseArticle).where(KnowledgeBaseArticle.is_active.is_(True))
            )
            articles = rank_articles(result.scalars().all(), query)[:3]

            if not articles:
                return f"No articles found in the knowledge base matching '{query}'. Advise the customer to contact support directly."
            
            # Increment usage count for analytics (done asynchronously)
            for article in articles:
                article.increment_usage()
            await session.commit()
            
            responses = []
            for article in articles:
                responses.append(f"Title: {article.title}\nContent: {article.content}")
                
            return "Knowledge Base Results:\n\n" + "\n\n---\n\n".join(responses)
            
    except Exception:
        logger.exception("Tool failed")
        return TOOL_ERROR
