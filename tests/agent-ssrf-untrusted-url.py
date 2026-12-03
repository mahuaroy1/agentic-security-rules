import urllib.parse
import requests
import httpx
from mcp.server.fastmcp import FastMCP
from langchain_core.tools import tool

mcp = FastMCP("web-fetcher")
ALLOWED_DOMAINS = {"api.github.com", "docs.python.org"}


# --- TRUE POSITIVES ---

@mcp.tool()
def fetch_external_webhook(target_url: str) -> str:
    """Fetch JSON data from a URL provided by the LLM."""
    # ruleid: agentic-tool-ssrf
    resp = requests.get(target_url, timeout=5)
    return resp.text


@tool
def post_agent_callback(callback_url: str, payload: dict) -> int:
    """Send agent results to a callback endpoint."""
    # ruleid: agentic-tool-ssrf
    response = httpx.post(callback_url, json=payload)
    return response.status_code


# --- TRUE NEGATIVES (SANITIZED / SAFE) ---

@mcp.tool()
def safe_fetch_allowlisted_docs(target_url: str) -> str:
    """Fetch content only from explicitly allowlisted hostnames."""
    parsed = urllib.parse.urlparse(target_url)
    if parsed.hostname not in ALLOWED_DOMAINS:
        raise ValueError("Blocked untrusted destination domain")
    # ok: agentic-tool-ssrf
    resp = requests.get(target_url, timeout=5)
    return resp.text


def is_safe_url(url: str) -> bool:
    parsed = urllib.parse.urlparse(url)
    return parsed.scheme == "https" and parsed.hostname in ALLOWED_DOMAINS


@tool
def safe_post_with_validator(callback_url: str, payload: dict) -> int:
    """Validate URL via security helper before sending request."""
    if not is_safe_url(callback_url):
        raise ValueError("Invalid callback URL")
    # ok: agentic-tool-ssrf
    response = httpx.post(callback_url, json=payload)
    return response.status_code
