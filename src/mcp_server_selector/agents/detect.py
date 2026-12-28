"""Discover which agents are installed and pick one as active."""

from __future__ import annotations

import os

from .base import AgentAdapter
from .claude import ClaudeAdapter
from .codex import CodexAdapter
from .gemini import GeminiAdapter
from .goose import GooseAdapter

# Preference order if multiple installed and the user didn't pick one.
_PRIORITY: tuple[str, ...] = ("claude", "codex", "goose", "gemini")


def all_adapters() -> list[AgentAdapter]:
    return [ClaudeAdapter(), CodexAdapter(), GooseAdapter(), GeminiAdapter()]


def detect_all() -> list[AgentAdapter]:
    """Return adapters in priority order, regardless of whether installed."""
    adapters = {a.name: a for a in all_adapters()}
    return [adapters[n] for n in _PRIORITY]


def pick_active(override: str | None = None) -> AgentAdapter | None:
    """Pick the active adapter.

    Resolution order:
      1. explicit `override` (--agent flag)
      2. $MCP_SELECT_AGENT env var
      3. first installed in priority order
      4. None (no agent found)
    """
    env = os.environ.get("MCP_SELECT_AGENT")
    chosen_name = override or env
    if chosen_name:
        for a in all_adapters():
            if a.name == chosen_name:
                return a
        return None
    for a in detect_all():
        if a.info().installed:
            return a
    return None
