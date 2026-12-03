import os
from pathlib import Path
from mcp.server.fastmcp import FastMCP
from langchain_core.tools import tool

mcp = FastMCP("filesystem-server")
WORKSPACE_DIR = Path("/var/app/workspace").resolve()


# --- TRUE POSITIVES ---

@mcp.tool()
def read_project_file(filename: str) -> str:
    """Read a file from the workspace."""
    target = Path("/var/app/workspace") / filename
    # ruleid: mcp-tool-arbitrary-file-access
    return target.read_text(encoding="utf-8")


@tool
def delete_temp_artifact(artifact_path: str) -> str:
    """Delete a temporary build artifact."""
    # ruleid: mcp-tool-arbitrary-file-access
    os.remove(artifact_path)
    return "Deleted"


# --- TRUE NEGATIVES (SANITIZED / SAFE) ---

@mcp.tool()
def safe_read_project_file(filename: str) -> str:
    """Read a file strictly confined to WORKSPACE_DIR."""
    candidate = (WORKSPACE_DIR / filename).resolve()
    if not candidate.is_relative_to(WORKSPACE_DIR):
        raise PermissionError("Access denied: path escapes workspace directory")
    # ok: mcp-tool-arbitrary-file-access
    return candidate.read_text(encoding="utf-8")


@tool
def safe_read_basename_only(filename: str) -> str:
    """Strip all directory components before reading."""
    safe_name = os.path.basename(filename)
    full_path = os.path.join("/var/app/workspace", safe_name)
    # ok: mcp-tool-arbitrary-file-access
    with open(full_path, "r", encoding="utf-8") as f:
        return f.read()
