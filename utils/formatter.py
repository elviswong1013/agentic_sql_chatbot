"""Output formatting utilities."""
from typing import Any
from tabulate import tabulate
from config import colorize, bold, COLORS


def format_query_result(result: dict) -> str:
    """Format query result for display.

    Args:
        result: Dictionary with 'columns' and 'rows' keys

    Returns:
        Formatted string
    """
    if not result.get("rows"):
        return colorize("No results found.", "assistant")

    columns = result.get("columns", [])
    rows = result.get("rows", [])

    # Convert rows to list of lists for tabulate
    if rows and hasattr(rows[0], "_asdict"):
        # Handle Row objects
        data = [[getattr(row, col, None) for col in columns] for row in rows]
    elif rows and isinstance(rows[0], (list, tuple)):
        data = list(rows)
    elif rows and isinstance(rows[0], dict):
        data = [[row.get(col) for col in columns] for row in rows]
    else:
        data = []

    # Format table
    table = tabulate(
        data,
        headers=columns,
        tablefmt="fancy_grid",
        maxcolwidths=30
    )

    # Add row count
    row_count = len(rows)
    count_msg = f"\n{colorize('📊 ', 'accent')}{bold(f'{row_count} row(s) returned')}"

    return f"{colorize(table, 'text')}{count_msg}"


def format_sql_query(sql: str) -> str:
    """Format SQL query for display.

    Args:
        sql: SQL query string

    Returns:
        Formatted SQL string
    """
    # Basic SQL formatting
    keywords = ["SELECT", "FROM", "WHERE", "AND", "OR", "ORDER BY", "GROUP BY",
                "HAVING", "LIMIT", "JOIN", "LEFT JOIN", "RIGHT JOIN", "INNER JOIN",
                "ON", "INSERT", "INTO", "VALUES", "UPDATE", "SET", "DELETE", "CREATE TABLE"]

    formatted = sql
    for keyword in keywords:
        formatted = formatted.replace(keyword, f"\n{keyword}")

    return colorize(formatted.strip(), "secondary")


def format_error(error: str) -> str:
    """Format error message for display.

    Args:
        error: Error message

    Returns:
        Formatted error string
    """
    return f"{colorize('❌ Error: ', 'error')}{colorize(error, 'error')}"


def format_success(message: str) -> str:
    """Format success message for display.

    Args:
        message: Success message

    Returns:
        Formatted success string
    """
    return f"{colorize('✓ ', 'assistant')}{colorize(message, 'assistant')}"


def format_info(message: str) -> str:
    """Format info message for display.

    Args:
        message: Info message

    Returns:
        Formatted info string
    """
    return f"{colorize('ℹ ', 'accent')}{message}"


def format_welcome() -> str:
    """Format welcome banner.

    Returns:
        Welcome message
    """
    banner = f"""
{colorize('═' * 60, 'primary')}
{colorize('     🤖 Agentic SQL Chatbot', 'bold')}
{colorize('═' * 60, 'primary')}

{bold('Welcome! I can help you query your database using natural language.')}

{colorize('📋 ', 'accent')}{bold('Example queries:')}
  • "Show me all customers"
  • "What products are in the Electronics category?"
  • "List orders from the last month"
  • "How many orders did each customer make?"
  • "What is the total revenue?"

{colorize('🔧 ', 'accent')}{bold('Commands:')}
  • {colorize('exit', 'user')} or {colorize('quit', 'user')} - End the session
  • {colorize('schema', 'user')} - View database schema
  • {colorize('clear', 'user')} - Clear screen

{colorize('─' * 60, 'secondary')}
    """
    return banner


def format_user_message(message: str) -> str:
    """Format user message for display.

    Args:
        message: User input

    Returns:
        Formatted message
    """
    return f"{colorize('👤 You: ', 'user')}{message}"


def format_assistant_message(message: str) -> str:
    """Format assistant message for display.

    Args:
        message: Assistant response

    Returns:
        Formatted message
    """
    return f"{colorize('🤖 Bot: ', 'assistant')}{message}"


def format_sql_execution(sql: str) -> str:
    """Format SQL execution notice.

    Args:
        sql: SQL being executed

    Returns:
        Formatted execution notice
    """
    return f"\n{colorize('⚡ Executing SQL:', 'accent')}\n{format_sql_query(sql)}"


def format_parsed_answer(answer: str) -> str:
    """Format parsed XML answer for display.

    Args:
        answer: Parsed natural language answer

    Returns:
        Formatted answer string
    """
    return f"\n{colorize('💡 Answer:', 'accent')}\n{colorize(answer, 'text')}"


def format_xml(xml: str) -> str:
    """Format XML for display.

    Args:
        xml: XML string

    Returns:
        Formatted XML string
    """
    return f"\n{colorize('📄 XML:', 'secondary')}\n{colorize(xml, 'secondary')}"
