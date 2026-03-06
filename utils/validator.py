"""Query validation utilities."""
import re
from typing import Optional, Tuple


# Dangerous SQL operations that should require confirmation
DANGEROUS_OPERATIONS = [
    "DROP",
    "TRUNCATE",
    "ALTER",
    "CREATE",
    "GRANT",
    "REVOKE",
]

# Write operations
WRITE_OPERATIONS = ["INSERT", "UPDATE", "DELETE", "REPLACE", "MERGE"]


def is_select_query(sql: str) -> bool:
    """Check if SQL is a SELECT query.

    Args:
        sql: SQL query string

    Returns:
        True if SELECT query
    """
    return sql.strip().upper().startswith("SELECT")


def is_write_query(sql: str) -> bool:
    """Check if SQL is a write query (INSERT, UPDATE, DELETE).

    Args:
        sql: SQL query string

    Returns:
        True if write query
    """
    sql_upper = sql.strip().upper()
    return any(sql_upper.startswith(op) for op in WRITE_OPERATIONS)


def is_dangerous_query(sql: str) -> bool:
    """Check if SQL contains dangerous operations.

    Args:
        sql: SQL query string

    Returns:
        True if dangerous operation detected
    """
    sql_upper = sql.strip().upper()
    return any(op in sql_upper for op in DANGEROUS_OPERATIONS)


def validate_sql_safety(sql: str, read_only: bool = False) -> Tuple[bool, Optional[str]]:
    """Validate SQL query for safety.

    Args:
        sql: SQL query string
        read_only: Whether to enforce read-only mode

    Returns:
        Tuple of (is_safe, error_message)
    """
    if not sql or not sql.strip():
        return False, "Empty query"

    # Check for dangerous operations
    if is_dangerous_query(sql):
        return False, "This query contains potentially dangerous operations (DROP, TRUNCATE, ALTER, CREATE). Not allowed."

    # Check for write operations in read-only mode
    if read_only and is_write_query(sql):
        return False, "Write operations (INSERT, UPDATE, DELETE) are not allowed in read-only mode."

    return True, None


def extract_sql_from_response(response: str) -> Optional[str]:
    """Extract SQL query from LLM response.

    Sometimes the LLM returns SQL wrapped in markdown code blocks
    or with explanations. This extracts just the SQL.

    Args:
        response: LLM response string

    Returns:
        Extracted SQL or None
    """
    # Check for markdown code block
    if "```sql" in response:
        match = re.search(r"```sql\s*(.*?)\s*```", response, re.DOTALL | re.IGNORECASE)
        if match:
            return match.group(1).strip()

    if "```" in response:
        match = re.search(r"```\s*(.*?)\s*```", response, re.DOTALL)
        if match:
            return match.group(1).strip()

    # Check for SQL keyword at start
    lines = response.strip().split("\n")
    for line in lines:
        line = line.strip()
        if line.upper().startswith(("SELECT", "INSERT", "UPDATE", "DELETE")):
            return line

    # Return the whole response if no SQL found
    return response.strip() if response.strip() else None


def requires_confirmation(sql: str) -> bool:
    """Check if query requires user confirmation.

    Args:
        sql: SQL query string

    Returns:
        True if confirmation required
    """
    return is_write_query(sql) or is_dangerous_query(sql)


def format_confirmation_message(sql: str) -> str:
    """Format a confirmation request message.

    Args:
        sql: SQL query string

    Returns:
        Confirmation message
    """
    if is_dangerous_query(sql):
        return (
            "⚠️ This query will perform a potentially destructive operation.\n"
            f"SQL: {sql}\n\n"
            "Type 'yes' to confirm or 'no' to cancel:"
        )

    if is_write_query(sql):
        op = "modify" if "UPDATE" in sql.upper() or "DELETE" in sql.upper() else "add"
        return (
            f"⚠️ This query will {op} data in your database.\n"
            f"SQL: {sql}\n\n"
            "Type 'yes' to confirm or 'no' to cancel:"
        )

    return ""
