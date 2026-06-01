"""Claude Code adapter."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from .base import AgentAdapter, AgentInfo


class ClaudeAdapter(AgentAdapter):
    name = "claude"
    display = "Claude Code"
    supported = True

    def __init__(self, scope: str = "user") -> None:
        self.scope = scope

    def _binary(self) -> str | None:
        return shutil.which("claude")

    def _config_path(self) -> Path:
        return Path.home() / ".claude.json"

    def info(self) -> AgentInfo:
        binary = self._binary()
        version = None
        if binary:
            try:
                r = subprocess.run(
                    [binary, "--version"],
                    capture_output=True,
                    text=True,
                    timeout=5,
                )
                if r.returncode == 0:
                    version = r.stdout.strip().splitlines()[0]
            except (subprocess.TimeoutExpired, OSError):
                pass
        return AgentInfo(
            name=self.name,
            display=self.display,
            binary=binary,
            version=version,
            config_path=self._config_path() if binary else None,
            supported=self.supported,
        )

    def enabled_names(self) -> set[str]:
        path = self._config_path()
        if not path.exists():
            return set()
        try:
            data = json.loads(path.read_text())
        except (OSError, json.JSONDecodeError):
            return set()
        return set((data.get("mcpServers") or {}).keys())

    def add(self, name: str, json_str: str) -> tuple[bool, str]:
        binary = self._binary()
        if not binary:
            return False, "claude binary nicht im PATH"
        r = subprocess.run(
            [binary, "mcp", "add-json", name, json_str, "--scope", self.scope],
            capture_output=True,
            text=True,
        )
        msg = (r.stderr or r.stdout).strip()
        return r.returncode == 0, msg

    def remove(self, name: str) -> tuple[bool, str]:
        binary = self._binary()
        if not binary:
            return False, "claude binary nicht im PATH"
        r = subprocess.run(
            [binary, "mcp", "remove", name, "--scope", self.scope],
            capture_output=True,
            text=True,
        )
        msg = (r.stderr or r.stdout).strip()
        return r.returncode == 0, msg
