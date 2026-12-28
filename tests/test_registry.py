"""Basic smoke tests for registry loading."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from mcp_server_selector.registry import MCPServer, load_registry, registry_by_name


def test_from_dict_string_json():
    s = MCPServer.from_dict({"name": "x", "json": '{"a":1}'})
    assert s.name == "x"
    assert json.loads(s.json) == {"a": 1}


def test_from_dict_object_json_gets_serialised():
    s = MCPServer.from_dict({"name": "x", "json": {"a": 1, "b": [2]}})
    assert json.loads(s.json) == {"a": 1, "b": [2]}


def test_from_dict_defaults():
    s = MCPServer.from_dict({"name": "y", "json": "{}"})
    assert s.description == ""
    assert s.requires == ""
    assert s.tags == []


def test_load_registry_example(tmp_path: Path):
    src = Path(__file__).parent.parent / "examples" / "registry.yml"
    if not src.is_file():
        pytest.skip("example registry missing")
    reg = load_registry(src)
    names = [s.name for s in reg]
    assert "filesystem" in names
    assert "github" in names
    by_name = registry_by_name(reg)
    assert by_name["github"].requires
