"""Separate forensic audit trail daemon (`ash auditd`) and integrity verifier.

Runs as an independent process listening on localhost HTTP (`POST /events`, `GET /health`).
Every received event is appended to an append-only JSONL file with a SHA-256 hash chain:
    entry_hash = sha256(canonical_json({seq, received_at, prev_hash, event_type, payload}))

Any post-hoc modification, insertion, or deletion breaks the chain and is caught by
`verify_audit_log(path)`.
"""

from __future__ import annotations

import hashlib
import json
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

GENESIS_HASH = "0" * 64


def compute_entry_hash(record_without_hash: dict[str, Any]) -> str:
    canonical = json.dumps(
        record_without_hash, sort_keys=True, separators=(",", ":"), default=str
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


class HashChainedAuditStore:
    """Thread-safe append-only hash-chained JSONL store."""

    def __init__(self, log_path: str | Path) -> None:
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._seq, self._prev_hash = self._load_tail_state()

    def _load_tail_state(self) -> tuple[int, str]:
        if not self.log_path.exists():
            return 0, GENESIS_HASH
        last_line = ""
        with self.log_path.open("r", encoding="utf-8") as fh:
            for line in fh:
                stripped = line.strip()
                if stripped:
                    last_line = stripped
        if not last_line:
            return 0, GENESIS_HASH
        record = json.loads(last_line)
        return int(record["seq"]), str(record["entry_hash"])

    def append(self, event_type: str, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            seq = self._seq + 1
            received_at = datetime.now(timezone.utc).isoformat()
            base_record = {
                "seq": seq,
                "received_at": received_at,
                "prev_hash": self._prev_hash,
                "event_type": event_type,
                "payload": payload,
            }
            entry_hash = compute_entry_hash(base_record)
            full_record = {**base_record, "entry_hash": entry_hash}

            with self.log_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(full_record, sort_keys=True, default=str) + "\n")
                fh.flush()

            self._seq = seq
            self._prev_hash = entry_hash
            return full_record


def create_audit_server(
    log_path: str | Path,
    host: str = "127.0.0.1",
    port: int = 8787,
) -> ThreadingHTTPServer:
    store = HashChainedAuditStore(log_path)

    class AuditRequestHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            # Silence default stderr access logs to keep daemon output clean.
            return

        def do_GET(self) -> None:  # noqa: N802
            if self.path == "/health":
                body = json.dumps(
                    {"status": "ok", "log_path": str(store.log_path)}
                ).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            self.send_error(404, "Not Found")

        def do_POST(self) -> None:  # noqa: N802
            if self.path != "/events":
                self.send_error(404, "Not Found")
                return

            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length)
            try:
                data = json.loads(raw.decode("utf-8"))
                event_type = str(data.get("event_type", "unknown"))
                payload = data.get("payload", {})
                if not isinstance(payload, dict):
                    raise ValueError("payload must be a JSON object")
            except Exception as exc:
                err = json.dumps({"error": str(exc)}).encode("utf-8")
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(err)))
                self.end_headers()
                self.wfile.write(err)
                return

            record = store.append(event_type=event_type, payload=payload)
            resp = json.dumps(
                {"seq": record["seq"], "entry_hash": record["entry_hash"]}
            ).encode("utf-8")
            self.send_response(201)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(resp)))
            self.end_headers()
            self.wfile.write(resp)

    return ThreadingHTTPServer((host, port), AuditRequestHandler)


def verify_audit_log(log_path: str | Path) -> tuple[bool, int, str]:
    """Verify hash-chain continuity and integrity of a forensic JSONL file.

    Returns: (is_valid, total_records, message)
    """
    path = Path(log_path)
    if not path.exists():
        return False, 0, f"Audit log not found: {path}"

    expected_prev = GENESIS_HASH
    expected_seq = 1
    count = 0

    with path.open("r", encoding="utf-8") as fh:
        for line_no, raw in enumerate(fh, start=1):
            stripped = raw.strip()
            if not stripped:
                continue
            try:
                record = json.loads(stripped)
            except json.JSONDecodeError as exc:
                return False, count, f"Line {line_no}: invalid JSON ({exc})"

            if record.get("seq") != expected_seq:
                return (
                    False,
                    count,
                    f"Line {line_no}: sequence mismatch (expected {expected_seq}, got {record.get('seq')})",
                )
            if record.get("prev_hash") != expected_prev:
                return (
                    False,
                    count,
                    f"Line {line_no}: prev_hash mismatch (chain broken at seq={expected_seq})",
                )

            recorded_hash = record.get("entry_hash")
            base = {k: v for k, v in record.items() if k != "entry_hash"}
            recomputed = compute_entry_hash(base)
            if recorded_hash != recomputed:
                return (
                    False,
                    count,
                    f"Line {line_no}: entry_hash tampering detected at seq={expected_seq}",
                )

            expected_prev = recorded_hash
            expected_seq += 1
            count += 1

    return True, count, f"OK: {count} forensic audit records verified intact."
