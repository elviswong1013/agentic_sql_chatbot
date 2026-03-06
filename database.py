"""Database connection and schema management."""
import sqlite3
from pathlib import Path
from typing import Any, Optional
from sqlalchemy import create_engine, text, inspect
from sqlalchemy.engine import Engine, Result
from config import DATABASE_URL, DATA_DIR


class DatabaseManager:
    """Manages database connections and schema."""

    def __init__(self, db_url: str = DATABASE_URL):
        """Initialize database manager.

        Args:
            db_url: SQLAlchemy database URL
        """
        self.db_url = db_url
        self.engine: Optional[Engine] = None
        self._setup_engine()

    def _setup_engine(self):
        """Create SQLAlchemy engine."""
        # Handle SQLite specifically to ensure data directory exists
        if self.db_url.startswith("sqlite"):
            db_path = self.db_url.replace("sqlite:///", "")
            if not db_path.startswith("/") and not db_path.startswith("C:"):
                db_path = DATA_DIR / db_path
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
            self.db_url = f"sqlite:///{db_path}"

        self.engine = create_engine(self.db_url, echo=False)

    def get_schema(self) -> str:
        """Get database schema as a string.

        Returns:
            String describing all tables and their columns
        """
        inspector = inspect(self.engine)
        schema_parts = []

        for table_name in inspector.get_table_names():
            schema_parts.append(f"Table: {table_name}")
            columns = inspector.get_columns(table_name)
            for col in columns:
                col_type = col["type"]
                nullable = "NULL" if col["nullable"] else "NOT NULL"
                primary = "PRIMARY KEY" if col.get("primary_key") else ""
                schema_parts.append(
                    f"  - {col['name']}: {col_type} {nullable} {primary}".strip()
                )
            schema_parts.append("")

        return "\n".join(schema_parts)

    def execute_query(self, query: str, params: Optional[dict] = None) -> tuple[bool, Any, Optional[str]]:
        """Execute a SQL query.

        Args:
            query: SQL query to execute
            params: Optional parameters for the query

        Returns:
            Tuple of (success, results, error_message)
        """
        try:
            with self.engine.connect() as conn:
                if params:
                    result = conn.execute(text(query), params)
                else:
                    result = conn.execute(text(query))

                # Handle SELECT queries
                if result.returns_rows:
                    rows = result.fetchall()
                    columns = list(result.keys())
                    return True, {"columns": columns, "rows": rows}, None
                else:
                    # Handle INSERT, UPDATE, DELETE
                    conn.commit()
                    return True, {"rows_affected": result.rowcount}, None

        except Exception as e:
            return False, None, str(e)

    def execute_with_limit(self, query: str, max_rows: int = 100) -> tuple[bool, Any, Optional[str]]:
        """Execute query with row limit.

        Args:
            query: SQL query to execute
            max_rows: Maximum number of rows to return

        Returns:
            Tuple of (success, results, error_message)
        """
        # Check if query already has a limit
        query_upper = query.upper().strip()
        if "LIMIT" not in query_upper:
            # Add limit to SELECT queries
            if query_upper.startswith("SELECT"):
                query = f"{query.rstrip(';')} LIMIT {max_rows}"

        return self.execute_query(query)

    def get_table_preview(self, table_name: str, limit: int = 5) -> list:
        """Get preview of table data.

        Args:
            table_name: Name of the table
            limit: Number of rows to preview

        Returns:
            List of rows
        """
        success, result, error = self.execute_query(
            f"SELECT * FROM {table_name} LIMIT {limit}"
        )
        if success and result.get("rows"):
            return result["rows"]
        return []


def create_sample_database() -> DatabaseManager:
    """Create a sample e-commerce database with demo data.

    Returns:
        DatabaseManager instance
    """
    db = DatabaseManager()

    # Create tables
    create_tables_sql = """
    -- Customers table
    CREATE TABLE IF NOT EXISTS customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    -- Products table
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        price DECIMAL(10,2),
        category TEXT,
        stock INTEGER DEFAULT 0
    );

    -- Orders table
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER,
        order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        total DECIMAL(10,2),
        status TEXT DEFAULT 'pending',
        FOREIGN KEY (customer_id) REFERENCES customers(id)
    );

    -- Order Items table
    CREATE TABLE IF NOT EXISTS order_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER,
        product_id INTEGER,
        quantity INTEGER,
        price DECIMAL(10,2),
        FOREIGN KEY (order_id) REFERENCES orders(id),
        FOREIGN KEY (product_id) REFERENCES products(id)
    );
    """

    # Execute table creation
    with db.engine.connect() as conn:
        # Split and execute each statement
        for stmt in create_tables_sql.split(";"):
            stmt = stmt.strip()
            if stmt and not stmt.startswith("--"):
                try:
                    conn.execute(text(stmt))
                except Exception:
                    pass  # Table might already exist
        conn.commit()

    # Check if data exists
    success, result, _ = db.execute_query("SELECT COUNT(*) as cnt FROM customers")
    if success and result["rows"][0][0] > 0:
        return db  # Data already exists

    # Insert sample data
    sample_data_sql = """
    -- Insert customers
    INSERT OR IGNORE INTO customers (name, email) VALUES
        ('John Smith', 'john.smith@email.com'),
        ('Sarah Johnson', 'sarah.j@email.com'),
        ('Michael Brown', 'm.brown@email.com'),
        ('Emily Davis', 'emily.d@email.com'),
        ('David Wilson', 'd.wilson@email.com'),
        ('Lisa Anderson', 'lisa.a@email.com'),
        ('James Taylor', 'james.t@email.com'),
        ('Jennifer Martinez', 'jen.m@email.com'),
        ('Robert Garcia', 'robert.g@email.com'),
        ('Maria Rodriguez', 'maria.r@email.com');

    -- Insert products
    INSERT OR IGNORE INTO products (name, price, category, stock) VALUES
        ('Laptop Pro 15', 1299.99, 'Electronics', 50),
        ('Wireless Mouse', 29.99, 'Electronics', 200),
        ('USB-C Cable', 19.99, 'Electronics', 500),
        ('Mechanical Keyboard', 149.99, 'Electronics', 75),
        ('Monitor 27"', 399.99, 'Electronics', 30),
        ('Running Shoes', 89.99, 'Sports', 100),
        ('Yoga Mat', 24.99, 'Sports', 150),
        ('Water Bottle', 14.99, 'Sports', 300),
        ('Coffee Maker', 79.99, 'Kitchen', 60),
        ('Blender', 49.99, 'Kitchen', 80),
        ('Toaster', 34.99, 'Kitchen', 90),
        ('Desk Lamp', 44.99, 'Home', 120),
        ('Bookshelf', 199.99, 'Home', 25),
        ('Plant Pot Set', 29.99, 'Home', 200),
        ('Wall Clock', 19.99, 'Home', 150);

    -- Insert orders
    INSERT OR IGNORE INTO orders (customer_id, order_date, total, status) VALUES
        (1, '2024-01-15 10:30:00', 1429.97, 'completed'),
        (2, '2024-01-16 14:20:00', 179.98, 'completed'),
        (3, '2024-01-17 09:15:00', 399.99, 'completed'),
        (1, '2024-01-18 16:45:00', 54.98, 'pending'),
        (4, '2024-01-19 11:00:00', 134.98, 'completed'),
        (5, '2024-01-20 13:30:00', 299.99, 'shipped'),
        (2, '2024-01-21 15:10:00', 44.98, 'completed'),
        (6, '2024-01-22 10:00:00', 199.99, 'pending'),
        (7, '2024-01-23 12:45:00', 79.99, 'completed'),
        (8, '2024-01-24 14:30:00', 119.98, 'shipped');

    -- Insert order items
    INSERT OR IGNORE INTO order_items (order_id, product_id, quantity, price) VALUES
        (1, 1, 1, 1299.99),
        (1, 2, 1, 29.99),
        (1, 3, 5, 19.99),
        (2, 6, 1, 89.99),
        (2, 7, 1, 24.99),
        (2, 8, 4, 14.99),
        (3, 5, 1, 399.99),
        (4, 9, 1, 79.99),
        (4, 12, 1, 44.99),
        (5, 4, 1, 149.99),
        (6, 1, 1, 1299.99),
        (7, 10, 1, 49.99),
        (8, 13, 1, 199.99),
        (9, 9, 1, 79.99),
        (10, 14, 2, 29.99),
        (10, 15, 1, 19.99);
    """

    with db.engine.connect() as conn:
        for stmt in sample_data_sql.split(";"):
            stmt = stmt.strip()
            if stmt and not stmt.startswith("--"):
                try:
                    conn.execute(text(stmt))
                except Exception:
                    pass
        conn.commit()

    return db
