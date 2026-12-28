"""OpenAI Codex CLI adapter — detection only for v0.1.0."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from .base import AgentAdapter, AgentInfo


class CodexAdapter(AgentAdapter):
    name = "codex"
    display = "Codex CLI"
    supported = False  # mutations not yet implemented; PRs welcome

    def _binary(self) -> str | None:
        return shutil.which("codex")

    def _config_path(self) -> Path:
        return Path.home() / ".codex" / "config.toml"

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
        # Best-effort: parse TOML if present.
        path = self._config_path()
        if not path.exists():
            return set()
        try:
            import tomllib  # py311+
        except ImportError:
            return set()
        try:
            with path.open("rb") as f:
                data = tomllib.load(f)
        except (OSError, ValueError):
            return set()
        servers = data.get("mcp_servers") or data.get("mcpServers") or {}
        if isinstance(servers, dict):
            return set(servers.keys())
        return set()
