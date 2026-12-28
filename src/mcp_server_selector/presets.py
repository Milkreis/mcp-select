"""Named selection presets (save current set, restore later)."""

from __future__ import annotations

import yaml

from .config import presets_dir


def _path(name: str):
    return presets_dir() / f"{name}.yml"


def save(name: str, names: set[str]) -> None:
    d = presets_dir()
    d.mkdir(parents=True, exist_ok=True)
    _path(name).write_text(
        yaml.safe_dump({"servers": sorted(names)}, sort_keys=False, allow_unicode=True)
    )


def load(name: str) -> set[str]:
    p = _path(name)
    if not p.is_file():
        raise FileNotFoundError(f"Preset '{name}' nicht gefunden ({p})")
    data = yaml.safe_load(p.read_text()) or {}
    return set(data.get("servers") or [])


def list_presets() -> list[str]:
    d = presets_dir()
    if not d.exists():
        return []
    return sorted(p.stem for p in d.glob("*.yml"))


def delete(name: str) -> bool:
    p = _path(name)
    if not p.is_file():
        return False
    p.unlink()
    return True
