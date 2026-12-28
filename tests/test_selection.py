"""Tests for enabling/disabling: toggle, presets and --disable."""

from __future__ import annotations

from pathlib import Path

import pytest

from mcp_server_selector import cli
from mcp_server_selector import presets as preset_mod
from mcp_server_selector.agents.base import AgentAdapter, AgentInfo
from mcp_server_selector.registry import MCPServer

REGISTRY_YAML = """\
mcp_servers:
  - name: alpha
    json: '{"type":"stdio","command":"true"}'
  - name: beta
    json: '{"type":"stdio","command":"true"}'
"""


class FakeAdapter(AgentAdapter):
    name = "fake"
    display = "Fake Agent"
    supported = True

    def __init__(self, active: set[str]) -> None:
        self.active = set(active)
        self.added: list[str] = []
        self.removed: list[str] = []

    def info(self) -> AgentInfo:
        return AgentInfo(
            name=self.name,
            display=self.display,
            binary="/usr/bin/fake",
            version="1.0",
            config_path=None,
            supported=True,
        )

    def enabled_names(self) -> set[str]:
        return set(self.active)

    def add(self, name: str, json_str: str) -> tuple[bool, str]:
        self.active.add(name)
        self.added.append(name)
        return True, ""

    def remove(self, name: str) -> tuple[bool, str]:
        self.active.discard(name)
        self.removed.append(name)
        return True, ""


def _registry() -> list[MCPServer]:
    return [MCPServer(name="alpha"), MCPServer(name="beta")]


@pytest.fixture
def fake_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Registry file, isolated presets dir and a fake agent with one unmanaged server."""
    reg = tmp_path / "registry.yml"
    reg.write_text(REGISTRY_YAML)
    monkeypatch.setenv("MCP_SELECT_REGISTRY", str(reg))
    monkeypatch.setenv("MCP_SELECT_PRESETS", str(tmp_path / "presets"))
    adapter = FakeAdapter({"alpha", "handmade"})
    monkeypatch.setattr(cli, "pick_active", lambda _agent=None: adapter)
    return adapter


def test_apply_selection_adds_and_removes_registry_servers():
    adapter = FakeAdapter({"alpha"})
    changed = cli._apply_selection(adapter, _registry(), {"alpha"}, {"beta"})
    assert adapter.removed == ["alpha"]
    assert adapter.added == ["beta"]
    assert changed == 2


def test_apply_selection_never_removes_servers_outside_registry():
    adapter = FakeAdapter({"alpha", "handmade"})
    changed = cli._apply_selection(adapter, _registry(), {"alpha", "handmade"}, set())
    assert adapter.removed == ["alpha"]
    assert "handmade" in adapter.active
    assert changed == 1


def test_apply_selection_skips_unknown_desired_names():
    adapter = FakeAdapter(set())
    changed = cli._apply_selection(adapter, _registry(), set(), {"ghost"})
    assert adapter.added == []
    assert changed == 0


def test_disable_refuses_server_outside_registry(fake_env: FakeAdapter):
    with pytest.raises(SystemExit) as exc:
        cli.main(["--disable", "handmade"])
    assert exc.value.code not in (0, None)
    assert fake_env.removed == []
    assert "handmade" in fake_env.active


def test_disable_with_force_removes_server_outside_registry(fake_env: FakeAdapter):
    with pytest.raises(SystemExit) as exc:
        cli.main(["--disable", "handmade", "--force"])
    assert exc.value.code == 0
    assert fake_env.removed == ["handmade"]


def test_disable_registry_server_needs_no_force(fake_env: FakeAdapter):
    with pytest.raises(SystemExit) as exc:
        cli.main(["--disable", "alpha"])
    assert exc.value.code == 0
    assert fake_env.removed == ["alpha"]


def test_enable_unknown_server_fails(fake_env: FakeAdapter):
    with pytest.raises(SystemExit) as exc:
        cli.main(["--enable", "ghost"])
    assert exc.value.code not in (0, None)
    assert fake_env.added == []


def test_preset_roundtrip_keeps_unmanaged_server(fake_env: FakeAdapter):
    cli.main(["--preset-save", "work"])
    assert preset_mod.load("work") == {"alpha", "handmade"}

    # Switch to a different selection, then restore the preset.
    preset_mod.save("other", {"beta"})
    cli.main(["--preset-load", "other"])
    assert fake_env.active == {"beta", "handmade"}

    cli.main(["--preset-load", "work"])
    assert fake_env.active == {"alpha", "handmade"}


def test_preset_list_and_delete(fake_env: FakeAdapter):
    preset_mod.save("a", {"alpha"})
    preset_mod.save("b", {"beta"})
    assert preset_mod.list_presets() == ["a", "b"]
    assert preset_mod.delete("a") is True
    assert preset_mod.delete("a") is False
    assert preset_mod.list_presets() == ["b"]
