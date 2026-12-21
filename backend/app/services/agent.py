"""
LangGraph support agent: the model calls tools in a loop until it can answer.
"""

import logging
from collections.abc import Sequence
from typing import Annotated, TypedDict

from langchain_core.messages import BaseMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import BaseTool
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from app.services.router import get_llm_with_tools
from app.services.tools.billing_tools import get_billing_info
from app.services.tools.customer_tools import search_customer
from app.services.tools.kb_tools import search_knowledge_base
from app.services.tools.shipment_tools import (
    cancel_shipment,
    get_shipment_status,
    verify_and_get_shipment,
)

logger = logging.getLogger(__name__)

CUSTOMER_TOOLS = [
    get_shipment_status,
    verify_and_get_shipment,
    cancel_shipment,
    get_billing_info,
    search_knowledge_base,
]
# search_customer returns any customer's profile, so only admins may reach it.
ADMIN_TOOLS = [*CUSTOMER_TOOLS, search_customer]


class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


def build_graph(tools: Sequence[BaseTool]):
    async def call_model(state: AgentState, config: RunnableConfig):
        llm = get_llm_with_tools(tools)
        if llm is None:
            raise RuntimeError("No LLM provider key is configured.")
        system = SystemMessage(config["configurable"].get("system_prompt", ""))
        return {"messages": [await llm.ainvoke([system, *state["messages"]])]}

    def should_continue(state: AgentState) -> str:
        return "tools" if getattr(state["messages"][-1], "tool_calls", None) else END

    workflow = StateGraph(AgentState)
    workflow.add_node("call_model", call_model)
    workflow.add_node("tools", ToolNode(tools))
    workflow.set_entry_point("call_model")
    workflow.add_conditional_edges("call_model", should_continue, {"tools": "tools", END: END})
    workflow.add_edge("tools", "call_model")
    # Conversation memory lives in this process and is lost on restart.
    return workflow.compile(checkpointer=MemorySaver())


customer_graph = build_graph(CUSTOMER_TOOLS)
admin_graph = build_graph(ADMIN_TOOLS)


def get_graph(role: str | None):
    """Return the graph whose tools match the signed-in user's role."""
    return admin_graph if role == "admin" else customer_graph
