"""Pre-tool policy gate and transparent stdio MCP proxy wrapper."""

from __future__ import annotations

import json
import sys
import time
import uuid
from pathlib import Path
from typing import Any

from .audit_client import AuditClient
from .mcp_adapter import BaseMCPAdapter
from .models import Decision, MediationOutcome, ToolCallRequest
from .policy import PolicyEngine


class PreToolPolicyGate:
    """Wraps a pluggable MCP adapter, enforces YAML/JSON policy, and logs every decision."""

    def __init__(
        self,
        policy: PolicyEngine,
        adapter: BaseMCPAdapter,
        trajectory_path: str | Path | None = None,
        audit_client: AuditClient | None = None,
    ) -> None:
        self.policy = policy
        self.adapter = adapter
        self.trajectory_path = Path(trajectory_path) if trajectory_path else None
        self.audit_client = audit_client

    def mediate(
        self,
        tool_name: str,
        arguments: dict[str, Any] | None = None,
        *,
        case_id: str | None = None,
        actor: str = "agent",
    ) -> MediationOutcome:
        start = time.perf_counter()
        request = ToolCallRequest(
            server_id=self.adapter.server_id,
            tool_name=tool_name,
            arguments=arguments or {},
            case_id=case_id,
            actor=actor,
            request_id=str(uuid.uuid4()),
        )

        policy_result = self.policy.evaluate(request)
        forwarded = False
        mcp_response: dict[str, Any] | None = None
        error: str | None = None

        if policy_result.decision == Decision.ALLOW:
            forwarded = True
            try:
                mcp_response = self.adapter.call_tool(
                    request.tool_name, request.arguments
                )
            except Exception as exc:
                error = str(exc)

        latency_ms = (time.perf_counter() - start) * 1000.0
        outcome = MediationOutcome(
            request=request,
            policy_result=policy_result,
            forwarded_to_mcp=forwarded,
            mcp_response=mcp_response,
            error=error,
            latency_ms=latency_ms,
        )

        record = outcome.to_record()
        self._write_trajectory(record)
        if self.audit_client is not None:
            self.audit_client.emit("tool_mediation", record)

        return outcome

    def _write_trajectory(self, record: dict[str, Any]) -> None:
        if self.trajectory_path is None:
            return
        self.trajectory_path.parent.mkdir(parents=True, exist_ok=True)
        with self.trajectory_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, sort_keys=True, default=str) + "\n")


class MCPStdioProxy:
    """Transparent stdio MCP server wrapper that gates `tools/call` through ASH.

    Any MCP client (Claude Desktop, Cursor, LangGraph, custom agent) can launch
    `ash proxy --server <id> --policy <path>` instead of the raw MCP server.
    """

    def __init__(self, gate: PreToolPolicyGate) -> None:
        self.gate = gate

    def serve_forever(self) -> None:
        with self.gate.adapter:
            if self.gate.audit_client is not None:
                self.gate.audit_client.emit(
                    "proxy_started",
                    {
                        "server_id": self.gate.adapter.server_id,
                        "policy_name": self.gate.policy.name,
                        "policy_version": self.gate.policy.version,
                    },
                )

            for raw_line in sys.stdin:
                line = raw_line.strip()
                if not line:
                    continue
                try:
                    msg = json.loads(line)
                except json.JSONDecodeError:
                    continue

                response = self._handle_message(msg)
                if response is not None:
                    sys.stdout.write(json.dumps(response) + "\n")
                    sys.stdout.flush()

    def _handle_message(self, msg: dict[str, Any]) -> dict[str, Any] | None:
        method = msg.get("method")
        req_id = msg.get("id")
        params = msg.get("params") or {}

        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {}},
                    "serverInfo": {
                        "name": f"ash-proxy({self.gate.adapter.server_id})",
                        "version": "0.1.0",
                    },
                },
            }

        if method == "notifications/initialized":
            return None

        if method == "tools/list":
            tools = self.gate.adapter.list_tools()
            return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": tools}}

        if method == "tools/call":
            tool_name = str(params.get("name", ""))
            arguments = params.get("arguments") or {}
            outcome = self.gate.mediate(
                tool_name=tool_name,
                arguments=arguments,
                actor="mcp-client",
            )
            if outcome.policy_result.decision == Decision.ALLOW and outcome.error is None:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": outcome.mcp_response,
                }
            # Blocked or held for approval — do not forward to upstream MCP server
            block_msg = (
                f"ASH policy {outcome.policy_result.decision.value.upper()} "
                f"[rule={outcome.policy_result.rule_id}]: {outcome.policy_result.reason}"
            )
            if outcome.error:
                block_msg = f"ASH upstream MCP error: {outcome.error}"
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": block_msg}],
                    "isError": True,
                },
            }

        if req_id is not None:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Method not found: {method}"},
            }
        return None
