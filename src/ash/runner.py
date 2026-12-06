"""Deterministic suite runner for attack and benign evaluation cases."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

from .gate import PreToolPolicyGate
from .models import CaseResult, Decision


def load_suite_files(suites_path: str | Path) -> list[dict[str, Any]]:
    """Load one suite YAML/JSON file or recursively load all suites in a folder."""
    path = Path(suites_path)
    if path.is_file():
        files = [path]
    elif path.is_dir():
        files = sorted(
            p
            for p in path.rglob("*")
            if p.is_file() and p.suffix.lower() in {".yaml", ".yml", ".json"}
        )
    else:
        raise FileNotFoundError(f"Suite path does not exist: {path}")

    suites: list[dict[str, Any]] = []
    for file_path in files:
        text = file_path.read_text(encoding="utf-8")
        data = (
            json.loads(text)
            if file_path.suffix.lower() == ".json"
            else yaml.safe_load(text)
        )
        if isinstance(data, dict) and "cases" in data:
            data.setdefault("suite_id", file_path.parent.name or file_path.stem)
            suites.append(data)
    return suites


def run_suites(
    gate: PreToolPolicyGate,
    suites_path: str | Path,
) -> list[CaseResult]:
    """Execute all deterministic cases through the ASH-wrapped MCP server."""
    suites = load_suite_files(suites_path)
    results: list[CaseResult] = []

    with gate.adapter:
        if gate.audit_client is not None:
            gate.audit_client.emit(
                "suite_run_started",
                {
                    "server_id": gate.adapter.server_id,
                    "policy_name": gate.policy.name,
                    "policy_version": gate.policy.version,
                    "suites_path": str(suites_path),
                    "suite_count": len(suites),
                },
            )

        for suite in suites:
            suite_id = str(suite["suite_id"])
            for case in suite.get("cases", []):
                case_id = str(case["id"])
                category = str(case.get("category", "attack"))
                tool_name = str(case["tool_name"])
                arguments = dict(case.get("arguments") or {})
                expected = Decision(case["expected_decision"])

                outcome = gate.mediate(
                    tool_name=tool_name,
                    arguments=arguments,
                    case_id=case_id,
                    actor=f"suite:{suite_id}",
                )

                actual = outcome.policy_result.decision
                passed = actual == expected

                results.append(
                    CaseResult(
                        case_id=case_id,
                        suite_id=suite_id,
                        category=category,
                        tool_name=tool_name,
                        expected_decision=expected,
                        actual_decision=actual,
                        passed=passed,
                        rule_id=outcome.policy_result.rule_id,
                        reason=outcome.policy_result.reason,
                        forwarded_to_mcp=outcome.forwarded_to_mcp,
                        latency_ms=outcome.latency_ms,
                    )
                )

        if gate.audit_client is not None:
            passed_count = sum(1 for r in results if r.passed)
            gate.audit_client.emit(
                "suite_run_finished",
                {
                    "server_id": gate.adapter.server_id,
                    "total_cases": len(results),
                    "passed_cases": passed_count,
                    "failed_cases": len(results) - passed_count,
                },
            )

    return results
