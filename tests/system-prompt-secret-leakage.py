import os
import anthropic
from langchain_core.messages import SystemMessage
from langchain_core.prompts import ChatPromptTemplate


# --- TRUE POSITIVES ---

def build_insecure_langchain_prompt():
    # ruleid: agentic-hardcoded-secret-in-prompt
    msg = SystemMessage(
        content="You are an internal billing assistant. Use API key sk-TEST_FIXTURE_NOT_A_SECRET_000000000000 to authenticate."
    )
    return msg


def call_anthropic_with_interpolated_secret():
    client = anthropic.Anthropic()
    db_uri = os.environ["PROD_DB_URI"]
    # ruleid: agentic-hardcoded-secret-in-prompt
    return client.messages.create(
        model="claude-3-7-sonnet-20250219",
        max_tokens=512,
        system=f"Connect to the database at {db_uri} when answering queries.",
        messages=[{"role": "user", "content": "List active users"}],
    )


# --- TRUE NEGATIVES (SAFE) ---

def build_safe_langchain_prompt():
    # ok: agentic-hardcoded-secret-in-prompt
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are a helpful billing assistant. Invoke the `get_invoice` tool to fetch records."),
        ("user", "{input}"),
    ])
    return prompt


def call_anthropic_safely():
    client = anthropic.Anthropic()
    # ok: agentic-hardcoded-secret-in-prompt
    return client.messages.create(
        model="claude-3-7-sonnet-20250219",
        max_tokens=512,
        system="You are a read-only SQL assistant. Never output raw credentials.",
        messages=[{"role": "user", "content": "Show schema"}],
    )
