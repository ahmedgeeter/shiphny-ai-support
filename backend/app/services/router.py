"""
LLM selection for the support agent.

Every provider is reached through its OpenAI-compatible endpoint, because the
agent needs tool calling and ChatOpenAI supports it for all of them.
"""

import logging
import os
from typing import Optional, Sequence

from langchain_core.runnables import Runnable
from langchain_core.tools import BaseTool
from langchain_openai import ChatOpenAI

logger = logging.getLogger("shiphny.router")

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"


def get_available_llms() -> list[ChatOpenAI]:
    """Return one client per configured provider, in the order they are tried."""
    providers = [
        (
            os.getenv("GROQ_API_KEY"),
            os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
            GROQ_BASE_URL,
        ),
        (
            os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"),
            os.getenv("GEMINI_MODEL", "gemini-3.8-flash"),
            GEMINI_BASE_URL,
        ),
        (os.getenv("OPENAI_API_KEY"), os.getenv("OPENAI_MODEL", "gpt-4o-mini"), None),
    ]
    return [
        ChatOpenAI(
            model=model,
            api_key=key,
            base_url=base_url,
            temperature=0.1,
            timeout=30,
            max_retries=1,
        )
        for key, model, base_url in providers
        if key
    ]


def get_llm_with_tools(tools: Sequence[BaseTool]) -> Optional[Runnable]:
    """
    Return the first configured model with the rest as fallbacks, or None when
    no provider key is set.

    Tools are bound to each model before the fallbacks are attached:
    RunnableWithFallbacks has no bind_tools method.
    """
    bound = [llm.bind_tools(tools) for llm in get_available_llms()]
    if not bound:
        logger.warning("No LLM provider key is configured.")
        return None
    primary, *fallbacks = bound
    return primary.with_fallbacks(fallbacks) if fallbacks else primary
