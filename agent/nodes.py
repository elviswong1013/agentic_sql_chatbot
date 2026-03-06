"""LangGraph nodes for the SQL agent."""
from typing import Literal, Any
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from agent.state import AgentState
from utils.validator import (
    validate_sql_safety,
    extract_sql_from_response,
    requires_confirmation,
)
from utils.formatter import format_query_result
from config import OPENAI_API_KEY, OPENAI_MODEL, READ_ONLY_MODE, MAX_ROWS


# Global database reference (set by the agent)
_db = None


def set_database(db):
    """Set the global database reference."""
    global _db
    _db = db


def get_database():
    """Get the database reference."""
    return _db


# System prompt for SQL generation
SQL_GENERATION_SYSTEM = """You are a SQL expert assistant. Your task is to convert natural language queries into valid SQL queries based on the provided database schema.

Guidelines:
1. Generate ONLY the SQL query, no explanations
2. Use the exact table and column names from the schema
3. For SQLite, use DATE() and datetime functions appropriately
4. Always include proper JOINs when needed
5. Use aliases for clarity when joining tables
6. Keep queries efficient and readable

Database Schema:
{schema}

Remember: Output ONLY the SQL query, no markdown code blocks or explanations."""


SQL_GENERATION_HUMAN = """Convert this natural language query to SQL:

User Query: {user_input}

Context from conversation:
{context}

SQL Query:"""


# Initialize LLM
def get_llm() -> ChatOpenAI:
    """Get the OpenAI LLM instance."""
    return ChatOpenAI(
        model=OPENAI_MODEL,
        api_key=OPENAI_API_KEY,
        temperature=0,
    )


def analyze_intent(state: AgentState) -> AgentState:
    """Analyze user intent from input.

    Args:
        state: Current agent state

    Returns:
        Updated state with intent
    """
    user_input = state["user_input"]
    # Simple intent detection - could be enhanced with more sophisticated analysis
    if "schema" in user_input.lower() or "structure" in user_input.lower():
        state["intent"] = "schema"
    elif "help" in user_input.lower() or "what can" in user_input.lower():
        state["intent"] = "help"
    else:
        state["intent"] = "query"

    return state


def generate_sql(state: AgentState) -> AgentState:
    """Generate SQL query from natural language.

    Args:
        state: Current agent state

    Returns:
        Updated state with generated SQL
    """
    if state["intent"] in ("schema", "help"):
        state["generated_sql"] = None
        return state

    user_input = state["user_input"]
    schema = state["schema"]

    # Build context from previous messages
    context = ""
    for msg in state.get("messages", [])[-3:]:
        context += f"{msg['role']}: {msg['content']}\n"

    # Create prompt
    prompt = ChatPromptTemplate.from_messages([
        ("system", SQL_GENERATION_SYSTEM),
        ("human", SQL_GENERATION_HUMAN),
    ])

    # Generate SQL
    try:
        llm = get_llm()
        chain = prompt | llm

        response = chain.invoke({
            "schema": schema,
            "user_input": user_input,
            "context": context,
        })

        # Extract SQL from response
        sql = extract_sql_from_response(response.content)

        if sql:
            state["generated_sql"] = sql
            state["error"] = None
        else:
            state["error"] = "Could not generate a valid SQL query from the input."
            state["generated_sql"] = None

    except Exception as e:
        state["error"] = f"Error generating SQL: {str(e)}"
        state["generated_sql"] = None

    return state


def validate_query(state: AgentState) -> AgentState:
    """Validate generated SQL query.

    Args:
        state: Current agent state

    Returns:
        Updated state with validation result
    """
    if state["generated_sql"] is None:
        return state

    sql = state["generated_sql"]

    # Validate safety
    is_safe, error_msg = validate_sql_safety(sql, read_only=READ_ONLY_MODE)

    if not is_safe:
        state["error"] = error_msg
        state["generated_sql"] = None
        return state

    # Check if confirmation is needed
    state["needs_confirmation"] = requires_confirmation(sql)

    return state


def execute_query(state: AgentState) -> AgentState:
    """Execute SQL query against database.

    Args:
        state: Current agent state

    Returns:
        Updated state with query result
    """
    if state["generated_sql"] is None:
        return state

    # Handle confirmation
    if state["needs_confirmation"] and not state.get("confirmed", False):
        state["error"] = "Waiting for user confirmation"
        return state

    sql = state["generated_sql"]
    db = get_database()

    try:
        # Execute with row limit
        success, result, error = db.execute_with_limit(sql, MAX_ROWS)

        if success:
            state["query_result"] = result
            state["error"] = None
        else:
            state["error"] = error
            state["query_result"] = None

    except Exception as e:
        state["error"] = f"Error executing query: {str(e)}"
        state["query_result"] = None

    return state


def to_xml(state: AgentState) -> AgentState:
    """Convert query result to XML format.

    Args:
        state: Current agent state

    Returns:
        Updated state with XML result
    """
    if not state.get("query_result"):
        return state

    result = state["query_result"]

    if "columns" not in result or not result.get("rows"):
        state["xml_result"] = "<result></result>"
        return state

    columns = result["columns"]
    rows = result["rows"]

    # Convert rows to list of lists for easier processing
    data = []
    for row in rows:
        if hasattr(row, "_asdict"):
            data.append([getattr(row, col, None) for col in columns])
        elif isinstance(row, (list, tuple)):
            data.append(list(row))
        elif isinstance(row, dict):
            data.append([row.get(col) for col in columns])
        else:
            data.append([row])

    # Build XML
    xml_lines = ['<result>']
    for row_data in data:
        xml_lines.append('  <row>')
        for i, col in enumerate(columns):
            value = row_data[i] if i < len(row_data) else None
            # Escape XML special characters
            if value is not None:
                value_str = str(value)
                value_str = value_str.replace("&", "&amp;")
                value_str = value_str.replace("<", "&lt;")
                value_str = value_str.replace(">", "&gt;")
                value_str = value_str.replace('"', "&quot;")
                value_str = value_str.replace("'", "&apos;")
                xml_lines.append(f'    <{col}>{value_str}</{col}>')
            else:
                xml_lines.append(f'    <{col}/>')
        xml_lines.append('  </row>')
    xml_lines.append('</result>')

    state["xml_result"] = "\n".join(xml_lines)
    return state


# System prompt for XML parsing
XML_PARSING_SYSTEM = """You are a data analyst assistant. Your task is to analyze XML data from a database query result and provide a clear, natural language answer to the user's question.

Guidelines:
1. Analyze the XML data carefully
2. Provide a concise, accurate answer to the user's question
3. Include relevant numbers and details from the data
4. If the result is empty, clearly state that
5. Format your response in a friendly, conversational way
6. Do not just dump the raw data - summarize and explain it"""

XML_PARSING_HUMAN = """User Question: {user_input}

SQL Query Executed: {sql}

XML Result Data:
{xml_data}

Please provide a natural language answer to the user's question based on this data:"""


def parse_xml(state: AgentState) -> AgentState:
    """Parse XML result and generate natural language answer.

    Args:
        state: Current agent state

    Returns:
        Updated state with parsed answer
    """
    if not state.get("xml_result"):
        return state

    user_input = state["user_input"]
    xml_data = state["xml_result"]
    sql = state.get("generated_sql", "")

    # Create prompt
    prompt = ChatPromptTemplate.from_messages([
        ("system", XML_PARSING_SYSTEM),
        ("human", XML_PARSING_HUMAN),
    ])

    try:
        llm = get_llm()
        chain = prompt | llm

        response = chain.invoke({
            "user_input": user_input,
            "sql": sql,
            "xml_data": xml_data,
        })

        state["parsed_answer"] = response.content
        state["error"] = None

    except Exception as e:
        state["error"] = f"Error parsing XML: {str(e)}"
        state["parsed_answer"] = None

    return state


def format_result(state: AgentState) -> AgentState:
    """Format query result for display.

    Args:
        state: Current agent state

    Returns:
        Updated state with formatted result
    """
    from utils.formatter import format_parsed_answer, format_xml

    if state["query_result"]:
        result = state["query_result"]
        if "columns" in result:
            state["query_result"]["formatted"] = format_query_result(result)

    # Include parsed answer if available
    if state.get("parsed_answer"):
        formatted = format_parsed_answer(state["parsed_answer"])

        # Also include XML for reference
        if state.get("xml_result"):
            formatted += format_xml(state["xml_result"])

        state["query_result"]["formatted"] = formatted

    return state


def handle_schema_request(state: AgentState) -> AgentState:
    """Handle schema viewing request.

    Args:
        state: Current agent state

    Returns:
        Updated state with schema info
    """
    db = get_database()
    schema = db.get_schema()
    state["query_result"] = {
        "formatted": schema,
        "type": "schema"
    }
    return state


def handle_help(state: AgentState) -> AgentState:
    """Handle help request.

    Args:
        state: Current agent state

    Returns:
        Updated state with help info
    """
    help_text = """
Available commands and examples:

• "Show me all customers" - List all records from a table
• "What products are in the Electronics category?" - Filter by condition
• "How many orders did each customer make?" - Aggregation with COUNT
• "What is the total revenue?" - SUM aggregation
• "List the top 5 most expensive products" - ORDER BY with LIMIT
• "Show orders from January 2024" - Date filtering

You can also ask:
• "schema" - to see the database structure
• "help" - to see this message
"""
    state["query_result"] = {
        "formatted": help_text,
        "type": "help"
    }
    return state


def should_execute_sql(state: AgentState) -> Literal["execute", "skip"]:
    """Determine if SQL should be executed.

    Args:
        state: Current agent state

    Returns:
        Next node name
    """
    if state.get("generated_sql") and state.get("error") is None:
        return "execute"
    return "skip"


def needs_confirmation(state: AgentState) -> Literal["confirm", "execute"]:
    """Determine if confirmation is needed.

    Args:
        state: Current agent state

    Returns:
        Next node name
    """
    if state.get("needs_confirmation") and not state.get("confirmed", False):
        return "confirm"
    return "execute"


def is_schema_request(state: AgentState) -> Literal["schema", "query"]:
    """Check if request is for schema.

    Args:
        state: Current agent state

    Returns:
        Next node name
    """
    if state.get("intent") == "schema":
        return "schema"
    return "query"


def is_help_request(state: AgentState) -> Literal["help", "query"]:
    """Check if request is for help.

    Args:
        state: Current agent state

    Returns:
        Next node name
    """
    if state.get("intent") == "help":
        return "help"
    return "query"
