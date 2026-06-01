"""Filesystem path discovery for registry and presets."""

from __future__ import annotations

import os
from pathlib import Path

REGISTRY_ENV = "MCP_SELECT_REGISTRY"
PRESETS_ENV = "MCP_SELECT_PRESETS"
AGENT_ENV = "MCP_SELECT_AGENT"


def _xdg_config_home() -> Path:
    xdg = os.environ.get("XDG_CONFIG_HOME")
    return Path(xdg) if xdg else Path.home() / ".config"


def registry_search_paths() -> list[Path]:
    cfg = _xdg_config_home() / "mcp-select"
    return [
        cfg / "registry.yml",
        cfg / "registry.yaml",
        Path.home() / ".config" / "claude-mcp" / "registry.yml",
        Path("/etc/mcp-select/registry.yml"),
        Path("/etc/claude-mcp-registry.yml"),
        Path("./registry.yml"),
    ]


def discover_registry(override: str | os.PathLike | None = None) -> Path:
    """Return the first registry file found, or raise FileNotFoundError."""
    if override:
        return Path(override).expanduser()
    env = os.environ.get(REGISTRY_ENV)
    if env:
        return Path(env).expanduser()
    for p in registry_search_paths():
        if p.is_file():
            return p
    paths = "\n  ".join(str(p) for p in registry_search_paths())
    raise FileNotFoundError(
        "Keine MCP-Registry gefunden. Setze "
        f"{REGISTRY_ENV} oder lege eine Datei an unter:\n  {paths}"
    )


def presets_dir() -> Path:
    """Per-user directory for named presets."""
    env = os.environ.get(PRESETS_ENV)
    if env:
        return Path(env).expanduser()
    return _xdg_config_home() / "mcp-select" / "presets"
