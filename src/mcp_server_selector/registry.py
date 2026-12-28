"""Registry of MCP servers — descriptions, prerequisites, JSON configuration."""

from __future__ import annotations

import json as _json
from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class MCPServer:
    name: str
    description: str = ""
    requires: str = ""
    # JSON string accepted by `claude mcp add-json`. Stored as string for fidelity;
    # if the registry yaml stores a dict, it's serialised here.
    json: str = "{}"
    tags: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, d: dict) -> "MCPServer":
        raw = d.get("json", "{}")
        if not isinstance(raw, str):
            raw = _json.dumps(raw)
        return cls(
            name=d["name"],
            description=d.get("description", ""),
            requires=d.get("requires", ""),
            json=raw,
            tags=list(d.get("tags", []) or []),
        )


def load_registry(path: Path) -> list[MCPServer]:
    with path.open() as f:
        data = yaml.safe_load(f) or {}
    entries = data.get("mcp_servers") or data.get("mcpServers") or []
    return [MCPServer.from_dict(d) for d in entries]


def registry_by_name(registry: list[MCPServer]) -> dict[str, MCPServer]:
    return {s.name: s for s in registry}
