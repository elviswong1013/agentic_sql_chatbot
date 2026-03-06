# Agentic SQL Chatbot - Specification Document

## 1. Project Overview

**Project Name:** Agentic SQL Chatbot
**Project Type:** AI-powered database query assistant
**Core Functionality:** An intelligent chatbot that uses LangGraph and LangChain to interact with SQL databases, allowing users to query databases using natural language. The agent can understand user intent, generate SQL queries, execute them, and present results in a human-readable format.
**Target Users:** Database administrators, developers, analysts, and non-technical users who need to query databases without writing SQL

---

## 2. Technology Stack

- **Framework:** LangGraph (agent workflow orchestration)
- **LLM Integration:** LangChain with OpenAI API
- **Database:** SQLite (for demonstration, easily swappable to PostgreSQL/MySQL)
- **Python:** 3.10+
- **Key Libraries:**
  - langgraph
  - langchain
  - langchain-openai
  - langchain-community
  - sqlalchemy
  - python-dotenv

---

## 3. UI/UX Specification

### Layout Structure

**Command-line Interface (CLI)**
- Clean terminal-based chat interface
- Input prompt with clear indication of user/assistant turns
- Formatted output for query results
- Error messages in red/italic for visibility

### Visual Design

**Color Palette:**
- Primary: `#1E3A5F` (Deep navy blue)
- Secondary: `#2D5A7B` (Steel blue)
- Accent: `#4ECDC4` (Teal)
- User message: `#3B82F6` (Blue)
- Assistant message: `#10B981` (Green)
- Error: `#EF4444` (Red)
- Background: `#0F172A` (Dark slate)
- Text: `#F8FAFC` (Off-white)

**Typography:**
- Monospace font for SQL queries and data results
- Clear visual hierarchy between user input and bot responses

### Components

1. **Chat Interface**
   - Welcome banner with bot capabilities
   - Input field for natural language queries
   - Message history display
   - Query execution status indicator

2. **Result Display**
   - Formatted table output for query results
   - Row count information
   - Execution time display

3. **Error Handling**
   - Clear error messages with suggestions
   - SQL syntax error explanations

---

## 4. Functionality Specification

### Core Features

1. **Natural Language to SQL**
   - Convert user questions into SQL queries
   - Support SELECT, INSERT, UPDATE, DELETE operations
   - Handle complex queries with JOINs, aggregations, subqueries

2. **Schema Awareness**
   - Auto-detect database schema on startup
   - Provide table and column information to the LLM
   - Support schema exploration queries

3. **Query Execution**
   - Execute generated SQL safely
   - Return formatted results
   - Handle multiple result sets

4. **Error Recovery**
   - Detect SQL errors and auto-retry with corrections
   - Provide helpful error messages
   - Suggest query corrections

5. **Conversation Context**
   - Maintain chat history within session
   - Reference previous queries and results
   - Support follow-up questions

6. **Safety Features**
   - Read-only mode option (SELECT only)
   - Query confirmation for destructive operations
   - SQL injection prevention

### User Interactions

1. User enters a natural language query
2. Agent analyzes the query and database schema
3. Agent generates SQL query
4. Agent executes query (with optional confirmation)
5. Results are formatted and displayed
6. User can ask follow-up questions

### Edge Cases

- Empty results: Inform user no data was found
- Invalid queries: Explain the issue and suggest fixes
- Large result sets: Limit output and offer pagination
- Connection errors: Retry with exponential backoff

---

## 5. Architecture

### Agent Graph Structure

```
┌─────────────┐
│   START     │
└──────┬──────┘
       ▼
┌─────────────┐
│  ANALYZE    │ ──► Extract intent, identify tables/columns
└──────┬──────┘
       ▼
┌─────────────┐
│  GENERATE   │ ──► Generate SQL query from intent
└──────┬──────┘
       ▼
┌─────────────┐
│  VALIDATE   │ ──► Check query safety and validity
└──────┬──────┘
       ▼
┌─────────────┐
│  EXECUTE    │ ──► Run query against database
└──────┬──────┘
       ▼
┌─────────────┐
│  FORMAT     │ ──► Format results for display
└──────┬──────┘
       ▼
┌─────────────┐
│    END      │
└─────────────┘
```

### State Management

- **messages:** Chat history
- **generated_sql:** Current SQL query
- **query_result:** Execution results
- **error:** Error message if any
- **intent:** User's query intent

---

## 6. Database Schema (Demo)

**Sample Database: E-commerce**

```sql
-- Customers table
CREATE TABLE customers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Products table
CREATE TABLE products (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    price DECIMAL(10,2),
    category TEXT,
    stock INTEGER DEFAULT 0
);

-- Orders table
CREATE TABLE orders (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER,
    order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    total DECIMAL(10,2),
    status TEXT,
    FOREIGN KEY (customer_id) REFERENCES customers(id)
);

-- Order Items table
CREATE TABLE order_items (
    id INTEGER PRIMARY KEY,
    order_id INTEGER,
    product_id INTEGER,
    quantity INTEGER,
    price DECIMAL(10,2),
    FOREIGN KEY (order_id) REFERENCES orders(id),
    FOREIGN KEY (product_id) REFERENCES products(id)
);
```

---

## 7. Acceptance Criteria

1. **Startup:** Bot displays welcome message and connects to database
2. **Query Processing:** Natural language is converted to valid SQL
3. **Execution:** Queries execute successfully and return results
4. **Formatting:** Results display in readable table format
5. **Error Handling:** Errors are caught and displayed with helpful messages
6. **Conversation:** Chat history is maintained, follow-ups work
7. **Safety:** Destructive queries require confirmation in write mode
8. **Performance:** Queries complete within reasonable time (< 30s)

---

## 8. File Structure

```
agentic_sql_chatbot/
├── .env                    # Environment variables
├── requirements.txt        # Python dependencies
├── config.py               # Configuration settings
├── database.py             # Database connection and setup
├── schema.py               # Database schema definitions
├── agent/
│   ├── __init__.py
│   ├── state.py            # Agent state definitions
│   ├── nodes.py            # LangGraph nodes
│   └── graph.py            # LangGraph workflow
├── utils/
│   ├── __init__.py
│   ├── formatter.py        # Output formatting
│   └── validator.py        # Query validation
├── main.py                 # Entry point
└── README.md               # Documentation
```
