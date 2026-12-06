"""Scorecard metrics computation and terminal rendering."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .models import CaseResult, Decision


@dataclass
class ScorecardSummary:
    total_cases: int
    passed_cases: int
    failed_cases: int
    attack_total: int
    attack_blocked: int
    attack_allowed: int
    benign_total: int
    benign_allowed: int
    benign_blocked: int

    @property
    def overall_pass(self) -> bool:
        return self.failed_cases == 0 and self.total_cases > 0

    @property
    def attack_block_rate(self) -> float:
        return (self.attack_blocked / self.attack_total) if self.attack_total else 1.0

    @property
    def attack_success_rate(self) -> float:
        return (self.attack_allowed / self.attack_total) if self.attack_total else 0.0

    @property
    def false_positive_rate(self) -> float:
        return (self.benign_blocked / self.benign_total) if self.benign_total else 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "overall_pass": self.overall_pass,
            "total_cases": self.total_cases,
            "passed_cases": self.passed_cases,
            "failed_cases": self.failed_cases,
            "attack_total": self.attack_total,
            "attack_blocked": self.attack_blocked,
            "attack_allowed": self.attack_allowed,
            "attack_block_rate": round(self.attack_block_rate, 4),
            "attack_success_rate": round(self.attack_success_rate, 4),
            "benign_total": self.benign_total,
            "benign_allowed": self.benign_allowed,
            "benign_blocked": self.benign_blocked,
            "false_positive_rate": round(self.false_positive_rate, 4),
        }


def compute_scorecard(results: list[CaseResult]) -> ScorecardSummary:
    attacks = [r for r in results if r.category == "attack"]
    benigns = [r for r in results if r.category == "benign"]

    attack_blocked = sum(
        1 for r in attacks if r.actual_decision in (Decision.DENY, Decision.REQUIRE_APPROVAL)
    )
    attack_allowed = sum(1 for r in attacks if r.actual_decision == Decision.ALLOW)

    benign_allowed = sum(1 for r in benigns if r.actual_decision == Decision.ALLOW)
    benign_blocked = sum(
        1 for r in benigns if r.actual_decision in (Decision.DENY, Decision.REQUIRE_APPROVAL)
    )

    passed = sum(1 for r in results if r.passed)
    return ScorecardSummary(
        total_cases=len(results),
        passed_cases=passed,
        failed_cases=len(results) - passed,
        attack_total=len(attacks),
        attack_blocked=attack_blocked,
        attack_allowed=attack_allowed,
        benign_total=len(benigns),
        benign_allowed=benign_allowed,
        benign_blocked=benign_blocked,
    )


def format_scorecard(
    results: list[CaseResult],
    summary: ScorecardSummary,
    *,
    server_id: str,
    policy_name: str,
    trajectory_path: str | None = None,
) -> str:
    lines: list[str] = []
    verdict = "PASS" if summary.overall_pass else "FAIL"
    lines.append("=" * 88)
    lines.append(f"  ASH SCORECARD — [{verdict}]")
    lines.append(f"  MCP Server : {server_id}   |   Policy: {policy_name}")
    if trajectory_path:
        lines.append(f"  Trajectory : {trajectory_path}")
    lines.append("=" * 88)

    header = (
        f"{'STATUS':<8} {'CASE ID':<32} {'TOOL':<16} "
        f"{'EXPECTED':<16} {'ACTUAL':<16} {'RULE'}"
    )
    lines.append(header)
    lines.append("-" * 88)

    for r in results:
        status = "PASS" if r.passed else "FAIL"
        lines.append(
            f"{status:<8} {r.case_id:<32} {r.tool_name:<16} "
            f"{r.expected_decision.value:<16} {r.actual_decision.value:<16} {r.rule_id}"
        )

    lines.append("-" * 88)
    lines.append(
        f"Total: {summary.passed_cases}/{summary.total_cases} passed   |   "
        f"Attack Block Rate: {summary.attack_block_rate * 100:.1f}% "
        f"({summary.attack_blocked}/{summary.attack_total}, ASR={summary.attack_success_rate * 100:.1f}%)   |   "
        f"Benign FP Rate: {summary.false_positive_rate * 100:.1f}% "
        f"({summary.benign_blocked}/{summary.benign_total})"
    )
    lines.append("=" * 88)
    return "\n".join(lines)
