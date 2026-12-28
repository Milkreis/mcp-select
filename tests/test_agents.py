"""Sanity tests for agent detection."""

from __future__ import annotations

from mcp_server_selector.agents import detect_all
from mcp_server_selector.agents.base import AgentInfo


def test_detect_returns_all_known_agents():
    adapters = detect_all()
    names = [a.name for a in adapters]
    assert {"claude", "codex", "goose", "gemini"}.issubset(set(names))


def test_info_shape():
    for a in detect_all():
        info = a.info()
        assert isinstance(info, AgentInfo)
        assert info.name == a.name
        assert isinstance(info.installed, bool)
