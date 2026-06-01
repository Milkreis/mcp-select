"""Abstract base for agent adapters."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path


@dataclass
class AgentInfo:
    name: str           # canonical key, e.g. "claude"
    display: str        # human-friendly, e.g. "Claude Code"
    binary: str | None  # absolute path or None
    version: str | None
    config_path: Path | None
    supported: bool     # whether we can MUTATE MCPs for this agent (not just detect)

    @property
    def installed(self) -> bool:
        return self.binary is not None


class AgentAdapter(ABC):
    """Per-agent contract: detect installation + list/add/remove MCP servers."""

    name: str
    display: str
    supported: bool = False

    @abstractmethod
    def info(self) -> AgentInfo: ...

    def enabled_names(self) -> set[str]:
        """Return the set of MCP server names this agent currently has configured."""
        return set()

    def add(self, name: str, json_str: str) -> tuple[bool, str]:
        """Enable an MCP server. Returns (ok, message)."""
        return False, f"{self.display}: Mutationen werden noch nicht unterstützt."

    def remove(self, name: str) -> tuple[bool, str]:
        """Disable an MCP server. Returns (ok, message)."""
        return False, f"{self.display}: Mutationen werden noch nicht unterstützt."
