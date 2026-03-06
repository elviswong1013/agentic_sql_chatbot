"""LangGraph workflow definition."""
from typing import Literal
from langgraph.graph import StateGraph, END
from agent.state import AgentState, create_initial_state
from agent.nodes import (
    analyze_intent,
    generate_sql,
    validate_query,
    execute_query,
    to_xml,
    parse_xml,
    format_result,
    handle_schema_request,
    handle_help,
    should_execute_sql,
    is_schema_request,
    is_help_request,
    set_database,
)
from database import DatabaseManager


def create_agent_graph(schema: str) -> StateGraph:
    """Create the LangGraph agent workflow.

    Args:
        schema: Database schema string

    Returns:
        Compiled LangGraph workflow
    """
    # Create graph
    graph = StateGraph(AgentState)

    # Add nodes
    graph.add_node("analyze", analyze_intent)
    graph.add_node("generate_sql", generate_sql)
    graph.add_node("validate", validate_query)
    graph.add_node("execute", execute_query)
    graph.add_node("to_xml", to_xml)
    graph.add_node("parse_xml", parse_xml)
    graph.add_node("format", format_result)
    graph.add_node("schema_handler", handle_schema_request)
    graph.add_node("help_handler", handle_help)

    # Set entry point
    graph.set_entry_point("analyze")

    # Add conditional edges for intent
    graph.add_conditional_edges(
        "analyze",
        is_schema_request,
        {
            "schema": "schema_handler",
            "query": "help_check",
        }
    )

    # Add help check
    graph.add_node("help_check", is_help_request)
    graph.add_conditional_edges(
        "help_check",
        lambda state: state.get("intent", "query"),
        {
            "help": "help_handler",
            "query": "generate_sql",
        }
    )

    # Connect schema and help handlers to format
    graph.add_edge("schema_handler", "format")
    graph.add_edge("help_handler", "format")

    # Add conditional edge for SQL generation
    graph.add_conditional_edges(
        "generate_sql",
        should_execute_sql,
        {
            "execute": "validate",
            "skip": "format",
        }
    )

    # Add validation edge
    graph.add_edge("validate", "execute")

    # Add execution chain: execute -> to_xml -> parse_xml -> format
    graph.add_edge("execute", "to_xml")
    graph.add_edge("to_xml", "parse_xml")
    graph.add_edge("parse_xml", "format")

    # Connect format to end
    graph.add_edge("format", END)

    return graph


class SQLAgent:
    """SQL Agent that uses LangGraph for workflow management."""

    def __init__(self, db: DatabaseManager):
        """Initialize the agent.

        Args:
            db: Database manager instance
        """
        self.db = db
        self.schema = db.get_schema()

        # Set global database reference for nodes
        set_database(db)

        self.graph = create_agent_graph(self.schema)
        self.app = self.graph.compile()

    def process_query(self, user_input: str, confirmed: bool = False) -> AgentState:
        """Process a user query.

        Args:
            user_input: Natural language query
            confirmed: Whether user confirmed write operations

        Returns:
            Agent state with results
        """
        # Create initial state
        initial_state = create_initial_state(self.schema)
        initial_state["user_input"] = user_input
        initial_state["confirmed"] = confirmed
        initial_state["messages"] = [
            {"role": "user", "content": user_input}
        ]

        # Run the graph
        result = self.app.invoke(initial_state)

        return result

    def get_schema_info(self) -> str:
        """Get database schema information.

        Returns:
            Schema string
        """
        return self.schema
