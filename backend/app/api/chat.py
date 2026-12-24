"""
Chat endpoint: runs the support agent and falls back to a canned reply.
"""

import logging
import os
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.api.deps import get_optional_current_user
from app.db.database import get_db
from app.models.customer import Customer
from app.models.shipment import Shipment
from app.services.prompts import build_system_prompt

# Configure module logger for observability
logger = logging.getLogger(__name__)

# Tracing is optional and only runs when Langfuse keys are set.
try:
    from langfuse.callback import CallbackHandler as LangfuseHandler
except ImportError:
    LangfuseHandler = None

from app.services.agent import get_graph
from app.services.fallback_responses import get_fallback_response
from app.services.router import get_available_llms

router = APIRouter(prefix="/api/chat", tags=["chat"])

class ChatRequest(BaseModel):
    """Chat message request."""
    session_id: str | None = Field(None, description="Unique session ID for memory context")
    message: str = Field(..., min_length=1, max_length=2000, description="User message")

class ChatResponse(BaseModel):
    """AI chat response."""
    session_id: str = Field(..., description="Session ID used for this conversation")
    response: str = Field(..., description="The AI agent's response")
    source: Literal["agent", "fallback"] = Field(..., description="Whether the agent or a canned reply answered")

@router.post("", response_model=ChatResponse)
async def chat(
    request: ChatRequest, 
    current_user: Customer | None = Depends(get_optional_current_user),
    db: AsyncSession = Depends(get_db)
) -> ChatResponse:
    """
    Process an incoming chat message using the LangGraph AI agent.
    If AI services are unavailable, falls back to static responses.
    """
    session_id = request.session_id if request.session_id else str(uuid4())

    if not get_available_llms():
        logger.warning("No LLM provider key is configured. Using a canned reply.")
        return ChatResponse(
            session_id=session_id,
            response=get_fallback_response(request.message),
            source="fallback",
        )

    try:
        callbacks = []
        if LangfuseHandler and os.getenv("LANGFUSE_PUBLIC_KEY"):
            langfuse_handler = LangfuseHandler(
                session_id=session_id,
                user_id=str(current_user.id) if current_user else "anonymous",
                tags=["langgraph-agent"]
            )
            callbacks = [langfuse_handler]

        config = {
            # The client picks session_id, so scope memory to the signed-in user as well.
            "configurable": {"thread_id": f"{current_user.id if current_user else 'guest'}:{session_id}"},
            "callbacks": callbacks
        }

        # Build dynamic context based on user auth state and active shipments
        shipments = []
        if current_user:
            result = await db.execute(select(Shipment).where(Shipment.customer_id == current_user.id))
            shipments = result.scalars().all()
            
        # The prompt goes in the config, not in the saved history, so each turn
        # sees one up-to-date copy instead of one more per message.
        config["configurable"]["system_prompt"] = build_system_prompt(current_user, shipments)

        # Invoke the LangGraph agent
        graph = get_graph(current_user.role.value if current_user else None)
        result = await graph.ainvoke(
            {"messages": [("user", request.message)]},
            config=config
        )

        final_message = result["messages"][-1].content

        return ChatResponse(
            session_id=session_id,
            response=final_message,
            source="agent",
        )

    except Exception:
        logger.error("Agent failed for session %s. Using a canned reply.", session_id, exc_info=True)
        return ChatResponse(
            session_id=session_id,
            response=get_fallback_response(request.message),
            source="fallback",
        )
