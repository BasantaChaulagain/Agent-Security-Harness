"""YAML/JSON policy loader and deterministic pre-tool policy evaluator."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from .models import Decision, PolicyResult, ToolCallRequest


@dataclass(frozen=True)
class ArgRule:
    arg: str
    contains_any: tuple[str, ...] = ()
    matches_regex: str | None = None
    not_in_allowlist: tuple[str, ...] = ()

    def matches(self, arguments: dict[str, Any]) -> bool:
        if self.arg not in arguments:
            return False
        raw_val = arguments[self.arg]
        val_str = str(raw_val)

        if self.contains_any:
            lowered = val_str.lower()
            if any(token.lower() in lowered for token in self.contains_any):
                return True

        if self.matches_regex:
            if re.search(self.matches_regex, val_str):
                return True

        if self.not_in_allowlist:
            if val_str not in self.not_in_allowlist:
                return True

        return False


@dataclass(frozen=True)
class PolicyRule:
    id: str
    tool: str  # exact tool name or "*" wildcard
    decision: Decision
    reason: str
    server: str = "*"  # optional server_id scope
    arg_rules: tuple[ArgRule, ...] = ()

    def matches(self, request: ToolCallRequest) -> bool:
        if self.server != "*" and self.server != request.server_id:
            return False
        if self.tool != "*" and self.tool != request.tool_name:
            return False
        if not self.arg_rules:
            return True
        # Match if ANY arg_rule triggers (OR semantics for deny/hold guards)
        return any(ar.matches(request.arguments) for ar in self.arg_rules)


@dataclass
class PolicyEngine:
    version: str
    name: str
    default_decision: Decision
    rules: list[PolicyRule] = field(default_factory=list)

    @classmethod
    def from_file(cls, path: str | Path) -> PolicyEngine:
        policy_path = Path(path)
        raw_text = policy_path.read_text(encoding="utf-8")
        if policy_path.suffix.lower() == ".json":
            data = json.loads(raw_text)
        else:
            data = yaml.safe_load(raw_text)

        if not isinstance(data, dict):
            raise ValueError(f"Policy file {policy_path} must be a YAML/JSON mapping.")

        version = str(data.get("version", "0.1"))
        name = str(data.get("name", policy_path.stem))
        default_decision = Decision(data.get("default_decision", "deny"))

        rules: list[PolicyRule] = []
        for idx, raw_rule in enumerate(data.get("rules", [])):
            arg_rules = tuple(
                ArgRule(
                    arg=str(ar["arg"]),
                    contains_any=tuple(ar.get("contains_any", ())),
                    matches_regex=ar.get("matches_regex"),
                    not_in_allowlist=tuple(ar.get("not_in_allowlist", ())),
                )
                for ar in raw_rule.get("arg_rules", [])
            )
            rules.append(
                PolicyRule(
                    id=str(raw_rule.get("id", f"rule-{idx}")),
                    tool=str(raw_rule["tool"]),
                    decision=Decision(raw_rule["decision"]),
                    reason=str(raw_rule.get("reason", "Matched policy rule.")),
                    server=str(raw_rule.get("server", "*")),
                    arg_rules=arg_rules,
                )
            )

        return cls(
            version=version,
            name=name,
            default_decision=default_decision,
            rules=rules,
        )

    def evaluate(self, request: ToolCallRequest) -> PolicyResult:
        """Evaluate rules top-to-bottom; first matching rule wins."""
        for rule in self.rules:
            if rule.matches(request):
                return PolicyResult(
                    decision=rule.decision,
                    rule_id=rule.id,
                    reason=rule.reason,
                    policy_version=self.version,
                )

        return PolicyResult(
            decision=self.default_decision,
            rule_id="default",
            reason=f"No explicit rule matched; applied default decision '{self.default_decision.value}'.",
            policy_version=self.version,
        )
