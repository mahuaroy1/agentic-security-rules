import sqlite3
from openai import OpenAI
from mcp.server.fastmcp import FastMCP
import sqlalchemy

client = OpenAI()
mcp = FastMCP("analytics-server")


# --- TRUE POSITIVES ---

def query_from_llm_response(user_question: str, conn: sqlite3.Connection):
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": user_question}],
    )
    generated_sql = response.choices[0].message.content
    cursor = conn.cursor()
    # ruleid: agentic-prompt-to-sqli
    cursor.execute(f"SELECT * FROM orders WHERE status = '{generated_sql}'")
    return cursor.fetchall()


@mcp.tool()
def search_customer_records(customer_email: str, session) -> list:
    raw_query = "SELECT id, name FROM customers WHERE email = '%s'" % customer_email
    # ruleid: agentic-prompt-to-sqli
    return session.execute(sqlalchemy.text(raw_query)).fetchall()


# --- TRUE NEGATIVES (SANITIZED / SAFE) ---

def validate_sql_identifier(table_name: str) -> str:
    allowed_tables = {"orders", "products", "invoices"}
    if table_name not in allowed_tables:
        raise ValueError("Invalid table name")
    return table_name


def safe_parameterized_llm_query(user_question: str, conn: sqlite3.Connection):
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": user_question}],
    )
    extracted_status = response.choices[0].message.content
    cursor = conn.cursor()
    # ok: agentic-prompt-to-sqli
    cursor.execute("SELECT * FROM orders WHERE status = ?", (extracted_status,))
    return cursor.fetchall()


@mcp.tool()
def safe_allowlisted_table_query(table_name: str, conn: sqlite3.Connection):
    safe_table_name = validate_sql_identifier(table_name)
    cursor = conn.cursor()
    # ok: agentic-prompt-to-sqli
    cursor.execute(f"SELECT count(*) FROM {safe_table_name}")
    return cursor.fetchone()
