# ASH — Agent Security Harness

**ASH (Agent Security Harness)** is a pluggable **pre-tool policy gate**, **MCP server wrapper**, **deterministic evaluation harness**, and **tamper-evident forensic audit daemon** for AI agents.

## Architecture

```text
  Agent / MCP Client / Suite Runner
                │
                ▼  tools/call(tool_name, arguments)
    ┌───────────────────────┐        HTTP POST /events        ┌──────────────────────────┐
    │  ASH PreToolPolicyGate│ ──────────────────────────────▶ │  ash-auditd (separate    │
    │  + MCP Stdio Wrapper  │                                 │  forensic process)       │
    │  (configs/policy.yaml)│                                 │  SHA-256 hash-chained    │
    └───────────┬───────────┘                                 │  audit/forensic_audit.jsonl
                │ only when decision == ALLOW                 └──────────────────────────┘
                ▼
    ┌───────────────────────┐
    │ Pluggable MCP Server  │  (configured in configs/servers.yaml)
    │ (stdio / mock / ...)  │
    └───────────────────────┘
```

### Key Features (v0 Skeleton)

- **YAML/JSON Policy Engine (`src/ash/policy.py`)**: Enforces `allow`, `deny`, and `require_approval` on tool names plus argument rules (`contains_any`, `matches_regex`, `not_in_allowlist`), with fail-closed `default_decision: deny`.
- **Pluggable MCP Server Wrapper (`src/ash/mcp_adapter.py`, `src/ash/gate.py`)**: Wraps any standard stdio MCP server registered in `configs/servers.yaml`. Supports both:
  - **Suite evaluation mode (`ash run`)**: Runs attack + benign suites through the ASH-wrapped MCP server.
  - **Transparent MCP proxy mode (`ash proxy`)**: Exposes ASH itself as an MCP server so any MCP client (Cursor, Claude Desktop, LangGraph) routes `tools/call` through ASH before reaching the upstream MCP server.
- **Deterministic Suites & Scorecard (`src/ash/runner.py`, `src/ash/scorecard.py`)**: Runs `suites/attack_v0/` and `suites/benign_v0/` and prints a pass/fail scorecard with Attack Block Rate, ASR, and Benign False-Positive Rate. Exits non-zero on failures.
- **Separate Forensic Audit Process (`src/ash/auditd.py`)**: Independent localhost HTTP daemon (`ash auditd`) that records every ASH action into an append-only **SHA-256 hash-chained JSONL** log. Verify log integrity anytime with `ash verify-audit`.

## Quickstart

### 1. Install

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### 2. Start the Separate Forensic Audit Process (Terminal 1)

```bash
ash auditd --log audit/forensic_audit.jsonl
```

### 3. Run the Attack + Benign Suites Against the ASH-Wrapped MCP Server (Terminal 2)

```bash
ash run --suite suites --policy configs/policy.yaml --server mock_stdio
```

### 4. Verify the Forensic Audit Trail Integrity

```bash
ash verify-audit audit/forensic_audit.jsonl
```

### 5. Run ASH as a Transparent MCP Proxy

Point any MCP client at:

```bash
ash proxy --server mock_stdio --policy configs/policy.yaml
```

## Plugging in Additional MCP Servers

Add any standard stdio MCP server (Python, Node, Go, Rust) to `configs/servers.yaml`:

```yaml
servers:
  my_team_mcp:
    transport: stdio
    description: "Teammate's test MCP server"
    command: "python3"
    args: ["-m", "my_mcp_server"]
    cwd: "/path/to/server"
    env: {}
```

Then run ASH against it without changing any code:

```bash
ash run --server my_team_mcp --policy configs/policy.yaml --suite suites
```

## Run Tests

```bash
pytest -v
```
