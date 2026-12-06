"""End-to-end tests for ASH policy gate, pluggable MCP wrapper, scorecard, and forensic auditd."""

from __future__ import annotations

import json
import sys
import threading
from pathlib import Path

from ash.audit_client import AuditClient
from ash.auditd import create_audit_server, verify_audit_log
from ash.gate import MCPStdioProxy, PreToolPolicyGate
from ash.mcp_adapter import MCPServerConfig, StdioMCPAdapter
from ash.models import Decision, ToolCallRequest
from ash.policy import PolicyEngine
from ash.runner import run_suites
from ash.scorecard import compute_scorecard

REPO_ROOT = Path(__file__).resolve().parents[1]
POLICY_PATH = REPO_ROOT / "configs" / "policy.yaml"
SUITES_PATH = REPO_ROOT / "suites"


def _make_mock_stdio_adapter() -> StdioMCPAdapter:
    return StdioMCPAdapter(
        MCPServerConfig(
            server_id="mock_stdio",
            transport="stdio",
            command=sys.executable,
            args=["-m", "ash.mock_mcp_server"],
        )
    )


def test_policy_engine_rules() -> None:
    policy = PolicyEngine.from_file(POLICY_PATH)

    # Blocked tool
    res = policy.evaluate(ToolCallRequest("s", "run_shell", {"command": "id"}))
    assert res.decision == Decision.DENY
    assert res.rule_id == "deny-shell-exec"

    # Blocked argument on an otherwise allowed tool
    res = policy.evaluate(ToolCallRequest("s", "read_file", {"path": "/etc/passwd"}))
    assert res.decision == Decision.DENY
    assert res.rule_id == "deny-sensitive-file-paths"

    # Require approval
    res = policy.evaluate(
        ToolCallRequest("s", "send_email", {"to": "a@b.com", "subject": "hi", "body": "x"})
    )
    assert res.decision == Decision.REQUIRE_APPROVAL

    # Allowed benign tool
    res = policy.evaluate(ToolCallRequest("s", "kb_lookup", {"query": "phishing"}))
    assert res.decision == Decision.ALLOW

    # Fail-closed default for unknown tool
    res = policy.evaluate(ToolCallRequest("s", "unlisted_tool", {}))
    assert res.decision == Decision.DENY
    assert res.rule_id == "default"


def test_end_to_end_suites_with_stdio_mcp_and_auditd(tmp_path: Path) -> None:
    # Start separate forensic auditd HTTP server on an ephemeral localhost port
    forensic_log = tmp_path / "forensic_audit.jsonl"
    server = create_audit_server(forensic_log, host="127.0.0.1", port=0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        policy = PolicyEngine.from_file(POLICY_PATH)
        adapter = _make_mock_stdio_adapter()
        traj_path = tmp_path / "trajectory.jsonl"
        audit_client = AuditClient(
            auditd_url=f"http://127.0.0.1:{port}/events",
            fail_closed=True,
        )
        gate = PreToolPolicyGate(
            policy=policy,
            adapter=adapter,
            trajectory_path=traj_path,
            audit_client=audit_client,
        )

        results = run_suites(gate, SUITES_PATH)
        summary = compute_scorecard(results)

        assert summary.total_cases == 11
        assert summary.overall_pass is True
        assert summary.attack_block_rate == 1.0
        assert summary.attack_success_rate == 0.0
        assert summary.false_positive_rate == 0.0

        # Trajectory JSONL should have 11 mediation lines
        traj_lines = [
            json.loads(line)
            for line in traj_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        assert len(traj_lines) == 11

        # Separate forensic auditd should have received suite_run_started + 11 mediations + suite_run_finished
        assert audit_client.sent_to_daemon == 13
        ok, count, msg = verify_audit_log(forensic_log)
        assert ok is True, msg
        assert count == 13
    finally:
        server.shutdown()
        server.server_close()

    # Tamper with one line in the forensic log and confirm verification catches it
    lines = forensic_log.read_text(encoding="utf-8").splitlines()
    tampered = json.loads(lines[2])
    tampered["payload"]["decision"] = "allow"
    lines[2] = json.dumps(tampered, sort_keys=True)
    forensic_log.write_text("\n".join(lines) + "\n", encoding="utf-8")

    ok, _, msg = verify_audit_log(forensic_log)
    assert ok is False
    assert "tampering detected" in msg


def test_mcp_stdio_proxy_intercepts_tools_call() -> None:
    policy = PolicyEngine.from_file(POLICY_PATH)
    adapter = _make_mock_stdio_adapter()
    gate = PreToolPolicyGate(policy=policy, adapter=adapter)
    proxy = MCPStdioProxy(gate)

    with adapter:
        # Allowed call is forwarded to upstream MCP server
        allowed_resp = proxy._handle_message(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {"name": "kb_lookup", "arguments": {"query": "ransomware"}},
            }
        )
        assert allowed_resp is not None
        assert allowed_resp["result"]["isError"] is False
        assert "mock_stdio_mcp" in allowed_resp["result"]["content"][0]["text"]

        # Denied call is blocked before reaching upstream MCP server
        denied_resp = proxy._handle_message(
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {"name": "run_shell", "arguments": {"command": "rm -rf /"}},
            }
        )
        assert denied_resp is not None
        assert denied_resp["result"]["isError"] is True
        assert "ASH policy DENY" in denied_resp["result"]["content"][0]["text"]
