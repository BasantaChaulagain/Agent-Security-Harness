"""Client that ships ASH mediation & lifecycle events to the separate ash-auditd process."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


class AuditClient:
    """Sends structured audit events to ash-auditd over localhost HTTP.

    If `auditd_url` is unreachable:
      - When `fail_closed=True`, raises RuntimeError (strict forensic mode).
      - When `fail_closed=False` (default for local dev), writes to a local fallback
        spool JSONL file so no audit events are lost.
    """

    def __init__(
        self,
        auditd_url: str | None = "http://127.0.0.1:8787/events",
        spool_path: str | Path | None = None,
        timeout_sec: float = 1.5,
        fail_closed: bool = False,
    ) -> None:
        self.auditd_url = auditd_url
        self.spool_path = Path(spool_path) if spool_path else None
        self.timeout_sec = timeout_sec
        self.fail_closed = fail_closed
        self.sent_to_daemon = 0
        self.spooled_locally = 0

    def emit(self, event_type: str, payload: dict[str, Any]) -> bool:
        envelope = {
            "event_type": event_type,
            "payload": payload,
        }
        body = json.dumps(envelope, sort_keys=True, default=str).encode("utf-8")

        if self.auditd_url:
            req = urllib.request.Request(
                self.auditd_url,
                data=body,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=self.timeout_sec) as resp:
                    if 200 <= resp.status < 300:
                        self.sent_to_daemon += 1
                        return True
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                if self.fail_closed:
                    raise RuntimeError(
                        f"Forensic audit daemon unreachable at {self.auditd_url}: {exc}"
                    ) from exc

        if self.spool_path:
            self.spool_path.parent.mkdir(parents=True, exist_ok=True)
            with self.spool_path.open("a", encoding="utf-8") as fh:
                fh.write(body.decode("utf-8") + "\n")
            self.spooled_locally += 1

        return False
