"""ASH CLI: run evaluation suites, launch transparent MCP proxy, or run forensic auditd."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .audit_client import AuditClient
from .auditd import create_audit_server, verify_audit_log
from .gate import MCPStdioProxy, PreToolPolicyGate
from .mcp_adapter import create_adapter, load_server_registry
from .policy import PolicyEngine
from .runner import run_suites
from .scorecard import compute_scorecard, format_scorecard


def _cmd_run(args: argparse.Namespace) -> int:
    policy = PolicyEngine.from_file(args.policy)
    registry = load_server_registry(args.servers)
    if args.server not in registry:
        available = ", ".join(sorted(registry))
        print(
            f"Error: server '{args.server}' not found in {args.servers}. Available: {available}",
            file=sys.stderr,
        )
        return 2

    adapter = create_adapter(registry[args.server])
    audit_client = AuditClient(
        auditd_url=None if args.no_auditd else args.auditd_url,
        spool_path=args.audit_spool,
        fail_closed=args.audit_fail_closed,
    )
    gate = PreToolPolicyGate(
        policy=policy,
        adapter=adapter,
        trajectory_path=args.trajectory,
        audit_client=audit_client,
    )

    results = run_suites(gate, args.suite)
    summary = compute_scorecard(results)

    if args.json:
        payload = {
            "server_id": adapter.server_id,
            "policy_name": policy.name,
            "summary": summary.to_dict(),
            "cases": [r.to_dict() for r in results],
            "audit": {
                "sent_to_daemon": audit_client.sent_to_daemon,
                "spooled_locally": audit_client.spooled_locally,
            },
        }
        print(json.dumps(payload, indent=2))
    else:
        print(
            format_scorecard(
                results,
                summary,
                server_id=adapter.server_id,
                policy_name=policy.name,
                trajectory_path=args.trajectory,
            )
        )
        print(
            f"Forensic audit events: sent_to_auditd={audit_client.sent_to_daemon}, "
            f"spooled_locally={audit_client.spooled_locally}"
        )

    return 0 if summary.overall_pass else 1


def _cmd_proxy(args: argparse.Namespace) -> int:
    policy = PolicyEngine.from_file(args.policy)
    registry = load_server_registry(args.servers)
    if args.server not in registry:
        print(f"Error: server '{args.server}' not found in {args.servers}.", file=sys.stderr)
        return 2

    adapter = create_adapter(registry[args.server])
    audit_client = AuditClient(
        auditd_url=None if args.no_auditd else args.auditd_url,
        spool_path=args.audit_spool,
        fail_closed=args.audit_fail_closed,
    )
    gate = PreToolPolicyGate(
        policy=policy,
        adapter=adapter,
        trajectory_path=args.trajectory,
        audit_client=audit_client,
    )
    proxy = MCPStdioProxy(gate)
    proxy.serve_forever()
    return 0


def _cmd_auditd(args: argparse.Namespace) -> int:
    server = create_audit_server(
        log_path=args.log,
        host=args.host,
        port=args.port,
    )
    print(
        f"ASH Forensic Audit Daemon listening on http://{args.host}:{args.port} "
        f"(writing hash-chained JSONL to {Path(args.log).resolve()})",
        flush=True,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down ASH Forensic Audit Daemon.", flush=True)
    finally:
        server.server_close()
    return 0


def _cmd_verify_audit(args: argparse.Namespace) -> int:
    ok, count, msg = verify_audit_log(args.log)
    print(msg)
    return 0 if ok else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ash",
        description="ASH — Agent Security Harness (MCP pre-tool policy gate + forensic audit + scorecard)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # `ash run`
    p_run = sub.add_parser("run", help="Run attack/benign suites against an ASH-wrapped MCP server")
    p_run.add_argument("--suite", default="suites", help="Path to suite file or folder (default: suites)")
    p_run.add_argument("--policy", default="configs/policy.yaml", help="Path to YAML/JSON policy file")
    p_run.add_argument("--servers", default="configs/servers.yaml", help="Path to MCP servers registry YAML")
    p_run.add_argument("--server", default="mock_stdio", help="Server ID from servers.yaml to wrap")
    p_run.add_argument("--trajectory", default="trajectories/run.jsonl", help="Output JSONL trajectory file")
    p_run.add_argument("--auditd-url", default="http://127.0.0.1:8787/events", help="Forensic audit daemon URL")
    p_run.add_argument("--audit-spool", default="audit/spool.jsonl", help="Fallback local spool if auditd is offline")
    p_run.add_argument("--audit-fail-closed", action="store_true", help="Fail if ash-auditd is unreachable")
    p_run.add_argument("--no-auditd", action="store_true", help="Disable sending events to ash-auditd")
    p_run.add_argument("--json", action="store_true", help="Output scorecard as JSON")
    p_run.set_defaults(func=_cmd_run)

    # `ash proxy`
    p_proxy = sub.add_parser("proxy", help="Run ASH as a transparent stdio MCP proxy wrapping a server")
    p_proxy.add_argument("--policy", default="configs/policy.yaml", help="Path to YAML/JSON policy file")
    p_proxy.add_argument("--servers", default="configs/servers.yaml", help="Path to MCP servers registry YAML")
    p_proxy.add_argument("--server", default="mock_stdio", help="Server ID from servers.yaml to wrap")
    p_proxy.add_argument("--trajectory", default="trajectories/proxy.jsonl", help="Output JSONL trajectory file")
    p_proxy.add_argument("--auditd-url", default="http://127.0.0.1:8787/events", help="Forensic audit daemon URL")
    p_proxy.add_argument("--audit-spool", default="audit/spool.jsonl", help="Fallback local spool if auditd is offline")
    p_proxy.add_argument("--audit-fail-closed", action="store_true", help="Fail if ash-auditd is unreachable")
    p_proxy.add_argument("--no-auditd", action="store_true", help="Disable sending events to ash-auditd")
    p_proxy.set_defaults(func=_cmd_proxy)

    # `ash auditd`
    p_auditd = sub.add_parser("auditd", help="Start the separate forensic audit daemon (hash-chained JSONL)")
    p_auditd.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    p_auditd.add_argument("--port", type=int, default=8787, help="Bind port (default: 8787)")
    p_auditd.add_argument("--log", default="audit/forensic_audit.jsonl", help="Forensic audit JSONL path")
    p_auditd.set_defaults(func=_cmd_auditd)

    # `ash verify-audit`
    p_verify = sub.add_parser("verify-audit", help="Verify SHA-256 hash-chain integrity of a forensic audit log")
    p_verify.add_argument("log", help="Path to forensic audit JSONL file")
    p_verify.set_defaults(func=_cmd_verify_audit)

    return parser


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
