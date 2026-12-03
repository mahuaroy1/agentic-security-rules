# agentic-security-rules

An actively maintained **Semgrep** rule pack designed to detect high-severity vulnerabilities in Python AI agent frameworks (**LangChain**, **CrewAI**, **OpenAI / Anthropic SDKs**) and **Model Context Protocol (MCP)** servers.

## Problem Statement

Traditional Static Application Security Testing (SAST) tools treat HTTP request parameters as untrusted taint sources, while assuming internal function arguments and API responses are safe. In **agentic architectures**, this trust boundary is inverted:

1. **LLM Responses are Untrusted Taint Sources:** Prompt injection turns LLM outputs (`response.choices[0].message.content`, `chain.invoke(...)`) into attacker-controlled payloads.
2. **MCP & Agent Tools are Direct Entry Points:** Parameters passed into `@mcp.tool()` or `@tool` functions originate from external model contexts and can be weaponized for Local File Inclusion (LFI), SSRF, or RCE.
3. **System Prompts Leak Credentials:** Developers frequently interpolate hardcoded API keys or database URIs into system prompts for tool authentication, exposing secrets via prompt-extraction attacks.

## Architecture & Taint-Flow Overview

This rule pack leverages Semgrep's intraprocedural dataflow engine (`mode: taint`) to trace untrusted model outputs and tool parameters into dangerous execution sinks while recognizing domain-specific sanitizers.

```text
+---------------------------------------------------------------------------+
|                         UNTRUSTED TAINT SOURCES                           |
|  * LLM Outputs: response.choices[0].message.content, chain.invoke(...)    |
|  * Agent Tool Args: @mcp.tool() def fn(arg), @tool def fn(arg)            |
+-------------------------------------+-------------------------------------+
                                      |
                                      v
+---------------------------------------------------------------------------+
|                        SANITIZERS & GUARDRAILS                            |
|  * SQL: Parameterized bindings (cursor.execute(sql, (param,)))            |
|  * Exec: RestrictedPython, E2B/Docker sandboxes, ast.literal_eval         |
|  * Path: Path.resolve() + is_relative_to() / commonpath()                 |
|  * SSRF: Domain allowlists, ipaddress.ip_address(...).is_private          |
+-------------------------------------+-------------------------------------+
                                      | (Unvalidated Flow)
                                      v
+---------------------------------------------------------------------------+
|                         DANGEROUS EXECUTION SINKS                         |
|  * SQLi: cursor.execute(f"SELECT ... {taint}")                            |
|  * RCE:  eval(taint), exec(taint), subprocess.run(taint, shell=True)      |
|  * Path: open(taint), Path(taint).read_text(), shutil.rmtree(taint)       |
|  * SSRF: requests.get(taint), httpx.AsyncClient().get(taint)              |
+---------------------------------------------------------------------------+
```

## Installation & Quickstart

### Prerequisites
Install Semgrep CLI (`>= 1.75.0` recommended):

```bash
pip install semgrep
```

### Validate Rules & Run Test Suite
Verify rule YAML syntax and execute the inline test suite (`# ruleid:` / `# ok:`).

Windows PowerShell:

```powershell
semgrep --validate --config rules/
semgrep --test --config rules/ tests/
```

macOS or Linux:

```bash
semgrep --validate --config rules/
semgrep --test --config rules/ tests/
```

### Scan an Agentic Repository
Run the rule pack against a target codebase:

```bash
semgrep scan --config rules/ /path/to/your/agent-repo
```

### Generate SARIF Output for CI/CD & GitHub Security Tab
Export findings in SARIF 2.1.0 format:

```bash
semgrep scan --config rules/ --sarif --output results.sarif /path/to/your/agent-repo
```

## Rule Catalog & False-Positive Reduction

| Rule ID | Severity | CWE / OWASP | Target Vulnerability | False-Positive Reduction Strategy |
| :--- | :--- | :--- | :--- | :--- |
| `agentic-prompt-to-sqli` | `ERROR` | CWE-89<br>OWASP LLM01 / A03 | Untrusted LLM output or tool input concatenated into raw SQL queries. | Tracks taint in the SQL statement (not bound parameters); recognizes parameterized bindings, static SQL, and explicit identifier-validation helpers such as `validate_sql_identifier(...)`. |
| `agentic-unvalidated-code-exec` | `ERROR` | CWE-94<br>OWASP LLM02 / A03 | LLM-generated code or tool parameters passed to `eval`, `exec`, or `shell=True`. | Excludes execution routed through `RestrictedPython`, E2B/Docker sandboxes, and safe parsers like `ast.literal_eval`. |
| `mcp-tool-arbitrary-file-access` | `ERROR` | CWE-22<br>OWASP LLM07 / A01 | Unvalidated path parameters in `@mcp.tool()` or `@tool` functions passed to file I/O. | Recognizes `Path.resolve()` / `os.path.realpath()` paired with `is_relative_to()` or `startswith()` boundary validation. |
| `agentic-tool-ssrf` | `ERROR` | CWE-918<br>OWASP LLM07 / A10 | Untrusted URLs from LLM outputs or tool arguments passed to HTTP clients. | Suppresses alerts when URLs pass through domain allowlist validation, `urllib.parse` host checks, or private-IP blocking helpers. |
| `agentic-hardcoded-secret-in-prompt` | `WARNING` | CWE-798<br>OWASP LLM06 / A07 | Hardcoded API keys, bearer tokens, or DB credentials interpolated into system prompts. | Matches known credential prefixes (`sk-`, `ghp_`, `AKIA`, `Bearer `) and connection URI patterns inside prompt constructors. |
