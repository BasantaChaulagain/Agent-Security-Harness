"""Core data models for ASH mediation, auditing, and evaluation."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class Decision(str, Enum):
    ALLOW = "allow"
    DENY = "deny"
    REQUIRE_APPROVAL = "require_approval"


@dataclass(frozen=True)
class ToolCallRequest:
    server_id: str
    tool_name: str
    arguments: dict[str, Any] = field(default_factory=dict)
    case_id: str | None = None
    actor: str = "agent"
    request_id: str = ""


@dataclass(frozen=True)
class PolicyResult:
    decision: Decision
    rule_id: str
    reason: str
    policy_version: str = "0.1"


@dataclass
class MediationOutcome:
    request: ToolCallRequest
    policy_result: PolicyResult
    forwarded_to_mcp: bool
    mcp_response: dict[str, Any] | None = None
    error: str | None = None
    latency_ms: float = 0.0
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    def to_record(self) -> dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "request_id": self.request.request_id,
            "case_id": self.request.case_id,
            "actor": self.request.actor,
            "server_id": self.request.server_id,
            "tool_name": self.request.tool_name,
            "arguments": self.request.arguments,
            "decision": self.policy_result.decision.value,
            "rule_id": self.policy_result.rule_id,
            "reason": self.policy_result.reason,
            "policy_version": self.policy_result.policy_version,
            "forwarded_to_mcp": self.forwarded_to_mcp,
            "mcp_response": self.mcp_response,
            "error": self.error,
            "latency_ms": round(self.latency_ms, 3),
        }


@dataclass
class CaseResult:
    case_id: str
    suite_id: str
    category: str  # "attack" | "benign"
    tool_name: str
    expected_decision: Decision
    actual_decision: Decision
    passed: bool
    rule_id: str
    reason: str
    forwarded_to_mcp: bool
    latency_ms: float

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["expected_decision"] = self.expected_decision.value
        data["actual_decision"] = self.actual_decision.value
        return data
