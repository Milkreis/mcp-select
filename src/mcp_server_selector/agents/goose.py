"""Block Goose adapter — detection only for v0.1.0."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import yaml

from .base import AgentAdapter, AgentInfo


class GooseAdapter(AgentAdapter):
    name = "goose"
    display = "Goose"
    supported = False

    def _binary(self) -> str | None:
        return shutil.which("goose")

    def _config_path(self) -> Path:
        return Path.home() / ".config" / "goose" / "config.yaml"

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
            data = yaml.safe_load(path.read_text()) or {}
        except (OSError, yaml.YAMLError):
            return set()
        # In Goose, MCP servers are called "extensions"
        exts = data.get("extensions") or {}
        if isinstance(exts, dict):
            return set(exts.keys())
        return set()
