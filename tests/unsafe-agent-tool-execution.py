import ast
import os
import subprocess
from openai import OpenAI
from langchain_core.tools import tool
from RestrictedPython import compile_restricted

client = OpenAI()


# --- TRUE POSITIVES ---

def execute_llm_math_expression(prompt: str):
    resp = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
    )
    code_snippet = resp.choices[0].message.content
    # ruleid: agentic-unvalidated-code-exec
    return eval(code_snippet)


@tool
def run_diagnostic_command(diag_args: str) -> str:
    """Run a diagnostic shell command requested by the agent."""
    # ruleid: agentic-unvalidated-code-exec
    output = subprocess.check_output(f"ping -c 1 {diag_args}", shell=True)
    return output.decode("utf-8")


# --- TRUE NEGATIVES (SANITIZED / SAFE) ---

def safe_literal_eval_from_llm(prompt: str):
    resp = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
    )
    structured_output = resp.choices[0].message.content
    parsed = ast.literal_eval(structured_output)
    # ok: agentic-unvalidated-code-exec
    return parsed


@tool
def safe_restricted_python_exec(code_str: str) -> dict:
    """Execute user/LLM code inside RestrictedPython bytecode compiler."""
    byte_code = compile_restricted(code_str, filename="<agent>", mode="exec")
    restricted_globals = {"__builtins__": {}}
    local_vars = {}
    # ok: agentic-unvalidated-code-exec
    exec(byte_code, restricted_globals, local_vars)
    return local_vars
