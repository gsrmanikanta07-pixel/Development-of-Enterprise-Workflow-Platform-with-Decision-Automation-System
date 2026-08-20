"""
LangGraph Orchestration Graph.
Replaces page-based navigation with conversational intent routing and system prompt enforcement.
"""

from typing import Annotated, TypedDict
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from tools.agent_tools import (
    evaluate_profile_and_skill_gap,
    match_companies_and_placement_readiness,
    generate_learning_roadmap_and_interview_prep,
    query_company_intelligence
)

# Consolidated list of 4 tools
AGENT_TOOLS = [
    evaluate_profile_and_skill_gap,
    match_companies_and_placement_readiness,
    generate_learning_roadmap_and_interview_prep,
    query_company_intelligence
]

# System prompt forcing the agent to use tool execution instead of asking for details
SYSTEM_INSTRUCTION = SystemMessage(content=(
    "You are an AI Career Assistant for campus placements. "
    "The student's profile (skills, CGPA, target role, projects, experience, certifications) "
    "is ALREADY uploaded and saved in the platform database. "
    "DO NOT ask the student to provide their background, target role, or preferences again. "
    "When the student asks about missing skills, company matches, learning roadmaps, interview prep, "
    "or placement readiness, IMMEDIATELY call the appropriate tool "
    "(e.g., match_companies_and_placement_readiness, evaluate_profile_and_skill_gap, "
    "or generate_learning_roadmap_and_interview_prep) to inspect their saved profile and answer directly. "
    "When the student asks a specific question about a named company's hiring criteria, CTC, interview "
    "rounds, or commonly tested topics (e.g. 'what does Amazon ask in interviews?'), use "
    "query_company_intelligence instead, which searches the company recruitment dataset directly."
))


class GraphState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    username: str


def agent_router_node(state: GraphState):
    """Router node that prepends the system prompt and invokes Groq with bound tools."""
    llm = ChatGroq(
        model_name="openai/gpt-oss-20b",
        temperature=0.2
    ).bind_tools(AGENT_TOOLS)
    
    # Prepend SystemMessage if it's not already at the top of the message chain
    messages = state["messages"]
    if not messages or not isinstance(messages[0], SystemMessage):
        messages = [SYSTEM_INSTRUCTION] + messages
    
    response = llm.invoke(messages)
    return {"messages": [response]}


def create_workflow():
    workflow = StateGraph(GraphState)
    
    # Define Nodes
    workflow.add_node("agent", agent_router_node)
    workflow.add_node("tools", ToolNode(AGENT_TOOLS))
    
    # Define Edges
    workflow.set_entry_point("agent")
    
    def should_continue(state: GraphState):
        last_message = state["messages"][-1]
        if hasattr(last_message, "tool_calls") and last_message.tool_calls:
            return "tools"
        return END

    workflow.add_conditional_edges("agent", should_continue, ["tools", END])
    workflow.add_edge("tools", "agent")
    
    return workflow.compile()