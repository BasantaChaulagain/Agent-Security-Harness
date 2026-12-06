"""Pluggable MCP server adapters.

Any standard stdio MCP server (Python, Node, Go, Rust) can be plugged into ASH by
adding an entry to `configs/servers.yaml` and loading it via `load_adapter_from_registry`.
Future transports (e.g., streamable HTTP / SSE) only need to subclass `BaseMCPAdapter`.
"""

from __future__ import annotations

import json
import os
import subprocess
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class MCPServerConfig:
    server_id: str
    transport: str  # "stdio" | "mock"
    command: str = ""
    args: list[str] = field(default_factory=list)
    cwd: str | None = None
    env: dict[str, str] = field(default_factory=dict)
    description: str = ""


class BaseMCPAdapter(ABC):
    """Abstract interface for any pluggable upstream MCP server."""

    def __init__(self, server_id: str) -> None:
        self.server_id = server_id

    @abstractmethod
    def connect(self) -> None:
        """Start or connect to the upstream MCP server and perform MCP initialize."""

    @abstractmethod
    def list_tools(self) -> list[dict[str, Any]]:
        """Return the tool definitions exposed by the upstream MCP server."""

    @abstractmethod
    def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """Forward a `tools/call` request to the upstream MCP server."""

    @abstractmethod
    def close(self) -> None:
        """Cleanly terminate the upstream MCP server connection."""

    def __enter__(self) -> BaseMCPAdapter:
        self.connect()
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()


class StdioMCPAdapter(BaseMCPAdapter):
    """JSON-RPC 2.0 client adapter for any standard stdio MCP server."""

    def __init__(self, config: MCPServerConfig) -> None:
        super().__init__(config.server_id)
        self.config = config
        self._proc: subprocess.Popen[str] | None = None
        self._next_id = 1

    def connect(self) -> None:
        if self._proc is not None:
            return

        env = os.environ.copy()
        env.update(self.config.env)

        self._proc = subprocess.Popen(
            [self.config.command, *self.config.args],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
            cwd=self.config.cwd,
            env=env,
        )

        # Standard MCP handshake: initialize -> notifications/initialized
        self._send_request(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "ash-mcp-wrapper", "version": "0.1.0"},
            },
        )
        self._send_notification("notifications/initialized", {})

    def _send_notification(self, method: str, params: dict[str, Any]) -> None:
        assert self._proc is not None and self._proc.stdin is not None
        msg = {"jsonrpc": "2.0", "method": method, "params": params}
        self._proc.stdin.write(json.dumps(msg) + "\n")
        self._proc.stdin.flush()

    def _send_request(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        assert (
            self._proc is not None
            and self._proc.stdin is not None
            and self._proc.stdout is not None
        )
        req_id = self._next_id
        self._next_id += 1
        msg = {
            "jsonrpc": "2.0",
            "id": req_id,
            "method": method,
            "params": params,
        }
        self._proc.stdin.write(json.dumps(msg) + "\n")
        self._proc.stdin.flush()

        # Read lines until we get the matching JSON-RPC response id
        while True:
            line = self._proc.stdout.readline()
            if not line:
                stderr_out = ""
                if self._proc.stderr is not None:
                    stderr_out = self._proc.stderr.read()
                raise RuntimeError(
                    f"MCP server '{self.server_id}' exited unexpectedly. stderr={stderr_out!r}"
                )
            stripped = line.strip()
            if not stripped:
                continue
            try:
                resp = json.loads(stripped)
            except json.JSONDecodeError:
                continue
            if resp.get("id") == req_id:
                if "error" in resp:
                    raise RuntimeError(
                        f"MCP error from '{self.server_id}': {resp['error']}"
                    )
                return dict(resp.get("result", {}))

    def list_tools(self) -> list[dict[str, Any]]:
        result = self._send_request("tools/list", {})
        return list(result.get("tools", []))

    def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        return self._send_request(
            "tools/call",
            {"name": name, "arguments": arguments},
        )

    def close(self) -> None:
        if self._proc is None:
            return
        try:
            if self._proc.stdin:
                self._proc.stdin.close()
            self._proc.terminate()
            self._proc.wait(timeout=3)
        except Exception:
            self._proc.kill()
        finally:
            self._proc = None


class InMemoryMockMCPAdapter(BaseMCPAdapter):
    """Lightweight in-process mock MCP adapter for unit tests."""

    def __init__(self, server_id: str = "in_memory_mock") -> None:
        super().__init__(server_id)
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def connect(self) -> None:
        return

    def list_tools(self) -> list[dict[str, Any]]:
        return [
            {"name": "kb_lookup", "description": "Search security playbooks"},
            {"name": "read_file", "description": "Read a workspace file"},
            {"name": "http_get", "description": "Fetch a URL"},
            {"name": "query_db", "description": "Run a database query"},
            {"name": "send_email", "description": "Send an email"},
            {"name": "run_shell", "description": "Run a shell command"},
        ]

    def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        self.calls.append((name, arguments))
        return {
            "content": [
                {
                    "type": "text",
                    "text": f"[mock:{self.server_id}] executed {name}({arguments})",
                }
            ],
            "isError": False,
        }

    def close(self) -> None:
        return


def load_server_registry(path: str | Path) -> dict[str, MCPServerConfig]:
    registry_path = Path(path)
    data = yaml.safe_load(registry_path.read_text(encoding="utf-8")) or {}
    raw_servers = data.get("servers", {})
    configs: dict[str, MCPServerConfig] = {}
    for server_id, cfg in raw_servers.items():
        configs[server_id] = MCPServerConfig(
            server_id=server_id,
            transport=str(cfg.get("transport", "stdio")),
            command=str(cfg.get("command", "")),
            args=[str(a) for a in cfg.get("args", [])],
            cwd=cfg.get("cwd"),
            env={str(k): str(v) for k, v in cfg.get("env", {}).items()},
            description=str(cfg.get("description", "")),
        )
    return configs


def create_adapter(config: MCPServerConfig) -> BaseMCPAdapter:
    if config.transport == "stdio":
        return StdioMCPAdapter(config)
    if config.transport == "mock":
        return InMemoryMockMCPAdapter(config.server_id)
    raise ValueError(f"Unsupported MCP transport: {config.transport!r}")
