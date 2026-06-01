"""Google Gemini CLI adapter — detection only for v0.1.0."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from .base import AgentAdapter, AgentInfo


class GeminiAdapter(AgentAdapter):
    name = "gemini"
    display = "Gemini CLI"
    supported = False

    def _binary(self) -> str | None:
        return shutil.which("gemini")

    def _config_path(self) -> Path:
        return Path.home() / ".gemini" / "settings.json"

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
        cfg = self._config_path()
        return AgentInfo(
            name=self.name,
            display=self.display,
            binary=binary,
            version=version,
            config_path=cfg if cfg.exists() else None,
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
        servers = data.get("mcpServers") or {}
        if isinstance(servers, dict):
            return set(servers.keys())
        return set()
