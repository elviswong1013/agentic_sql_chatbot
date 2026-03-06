"""Agent state definitions for LangGraph."""
from typing import TypedDict, Optional, Any, List
from dataclasses import dataclass, field


@dataclass
class Message:
    """Chat message."""
    role: str  # "user" or "assistant"
    content: str


class AgentState(TypedDict):
    """State for the SQL agent.

    Attributes:
        messages: List of chat messages
        user_input: Current user input
        generated_sql: Generated SQL query
        query_result: Result from query execution
        xml_result: XML formatted result
        parsed_answer: Natural language answer from XML parsing
        error: Error message if any
        intent: User's query intent
        schema: Database schema information
        needs_confirmation: Whether query needs user confirmation
    """
    messages: List[Message]
    user_input: str
    generated_sql: Optional[str]
    query_result: Optional[dict]
    xml_result: Optional[str]
    parsed_answer: Optional[str]
    error: Optional[str]
    intent: Optional[str]
    schema: str
    needs_confirmation: bool
    confirmed: bool


def create_initial_state(schema: str) -> AgentState:
    """Create initial agent state.

    Args:
        schema: Database schema string

    Returns:
        Initial state dictionary
    """
    return {
        "messages": [],
        "user_input": "",
        "generated_sql": None,
        "query_result": None,
        "xml_result": None,
        "parsed_answer": None,
        "error": None,
        "intent": None,
        "schema": schema,
        "needs_confirmation": False,
        "confirmed": False,
    }
