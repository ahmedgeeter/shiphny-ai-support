import logging
import re
from collections.abc import Sequence

from langchain_core.tools import tool
from pydantic import BaseModel, Field
from sqlalchemy import or_, select

from app.db.database import AsyncSessionLocal
from app.models.knowledge_base import KnowledgeBaseArticle
from app.services.tools.errors import TOOL_ERROR

logger = logging.getLogger(__name__)

def _rank(articles: Sequence[KnowledgeBaseArticle], words: list[str]) -> list[KnowledgeBaseArticle]:
    """
    Best match first. A word counts more in the title or keywords than in the body,
    and less when many articles contain it, such as "shipping".
    """
    headings = [f"{a.title} {a.keywords or ''}".lower() for a in articles]
    bodies = [a.content.lower() for a in articles]
    scores = [0.0] * len(articles)
    for word in {w.lower() for w in words}:
        points = [3 * (word in h) + (word in b) for h, b in zip(headings, bodies)]
        found_in = sum(p > 0 for p in points)
        if found_in:
            scores = [s + p / found_in for s, p in zip(scores, points)]
    order = sorted(range(len(articles)), key=lambda i: scores[i], reverse=True)
    return [articles[i] for i in order]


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
            # We will split the query into words and search for any of them in title or content
            words = [w for w in re.findall(r"\w+", query) if len(w) > 2]
            if not words:
                words = [query.strip()]
                
            conditions = []
            for word in words:
                conditions.append(KnowledgeBaseArticle.title.ilike(f"%{word}%"))
                conditions.append(KnowledgeBaseArticle.content.ilike(f"%{word}%"))
                conditions.append(KnowledgeBaseArticle.keywords.ilike(f"%{word}%"))
                
            stmt = select(KnowledgeBaseArticle).where(
                KnowledgeBaseArticle.is_active.is_(True),
                or_(*conditions)
            )

            result = await session.execute(stmt)
            articles = _rank(result.scalars().all(), words)[:3]
            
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
