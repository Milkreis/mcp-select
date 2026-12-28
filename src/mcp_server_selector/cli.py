"""Command-line interface for mcp-select (flag-style)."""

from __future__ import annotations

import argparse
import json as _json
import os
import subprocess
import sys

from . import __version__
from . import presets as preset_mod
from .agents import detect_all, pick_active
from .config import discover_registry
from .registry import load_registry, registry_by_name


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _console():
    from rich.console import Console
    return Console()


def _load_state(args):
    """Returns (registry_list, active_set, adapter_or_None, registry_path)."""
    reg_path = discover_registry(args.registry)
    registry = load_registry(reg_path)
    adapter = pick_active(args.agent)
    active = adapter.enabled_names() if adapter else set()
    return registry, active, adapter, reg_path


def _require_writable_adapter(adapter):
    if adapter is None:
        sys.exit("Kein Agent gefunden. Installiere claude/codex/goose/gemini oder nutze --agent.")
    info = adapter.info()
    if not info.supported:
        sys.exit(
            f"{info.display} ist erkannt, aber Mutationen sind in dieser Version noch nicht "
            f"implementiert. Nutze einen anderen Agent via --agent oder MCP_SELECT_AGENT."
        )


# ─────────────────────────────────────────────────────────────────────────────
# Action handlers
# ─────────────────────────────────────────────────────────────────────────────

def cmd_info(args):
    from rich.table import Table

    console = _console()
    table = Table(show_header=True, header_style="bold")
    table.add_column("Agent")
    table.add_column("Status")
    table.add_column("Version", overflow="fold")
    table.add_column("Binary / Config", overflow="fold")

    active_adapter = pick_active(args.agent)
    active_name = active_adapter.info().name if active_adapter else None
    any_installed = False

    for adapter in detect_all():
        info = adapter.info()
        if info.installed:
            any_installed = True
            marker = "[bold green]→ aktiv[/]" if info.name == active_name else "[green]✓ installiert[/]"
            if not info.supported:
                marker += "  [yellow](detect-only)[/]"
        else:
            marker = "[dim]· nicht gefunden[/]"
        binary_or_cfg = (
            f"{info.binary}\n[dim]{info.config_path}[/]"
            if info.binary and info.config_path
            else (info.binary or "—")
        )
        table.add_row(info.display, marker, info.version or "—", binary_or_cfg)

    console.print(table)

    if not any_installed:
        console.print(
            "\n[yellow]no agent[/] — kein Agent-CLI im PATH gefunden. "
            "Falls du einen Proxy benutzt, setze [bold]--agent claude[/] explizit "
            "oder [bold]MCP_SELECT_AGENT=claude[/]."
        )

    try:
        reg_path = discover_registry(args.registry)
        reg = load_registry(reg_path)
        active = active_adapter.enabled_names() if active_adapter else set()
        active_in_reg = len(set(s.name for s in reg) & active)
        console.print(f"\n[bold]Registry:[/] {reg_path}  ([cyan]{len(reg)}[/] Einträge)")
        console.print(f"[bold]Aktiv:[/]    {active_in_reg} von {len(reg)} bekannten MCPs")
    except FileNotFoundError as e:
        console.print(f"\n[yellow]Hinweis:[/] {e}")


def cmd_list(args):
    from rich.table import Table

    registry, active, _adapter, _reg_path = _load_state(args)
    by_name = registry_by_name(registry)
    filt = args.list_filter or "all"

    if filt == "active":
        items = [by_name[n] for n in sorted(active) if n in by_name]
        unknown = sorted(active - set(by_name.keys()))
    elif filt == "deactivated":
        items = [s for s in registry if s.name not in active]
        unknown = []
    else:
        items = registry
        unknown = sorted(active - set(by_name.keys()))

    table = Table(show_header=True, header_style="bold")
    table.add_column("MCP-Server", style="cyan", no_wrap=True)
    table.add_column("Status", justify="center")
    table.add_column("Voraussetzung", overflow="fold")
    for s in items:
        status = "[green]✓ aktiv[/]" if s.name in active else "[dim]· aus[/]"
        table.add_row(s.name, status, s.requires or "—")

    console = _console()
    console.print(table)

    if unknown and filt in ("all", "active"):
        console.print(
            f"\n[yellow]Hinweis:[/] {len(unknown)} aktive MCP(s) sind nicht in der Registry "
            f"(Drift): {', '.join(unknown)}"
        )


def cmd_describe(args):
    registry, active, _adapter, _path = _load_state(args)
    by_name = registry_by_name(registry)
    name = args.describe
    if name not in by_name:
        sys.exit(f"Unbekannt: {name}")
    s = by_name[name]
    console = _console()
    console.print(f"[bold cyan]{s.name}[/]  {'[green]✓ aktiv[/]' if s.name in active else '[dim]· aus[/]'}")
    console.print(f"[bold]Beschreibung:[/] {s.description or '—'}")
    console.print(f"[bold]Voraussetzung:[/] {s.requires or '—'}")
    if s.tags:
        console.print(f"[bold]Tags:[/] {', '.join(s.tags)}")
    console.print("[bold]JSON-Konfig:[/]")
    try:
        formatted = _json.dumps(_json.loads(s.json), indent=2, ensure_ascii=False)
    except Exception:
        formatted = s.json
    console.print(formatted)


def cmd_enable(args):
    registry, _active, adapter, _path = _load_state(args)
    _require_writable_adapter(adapter)
    by_name = registry_by_name(registry)
    name = args.enable
    if name not in by_name:
        sys.exit(f"Unbekannt: {name}")
    ok, msg = adapter.add(name, by_name[name].json)
    print(f"{'+' if ok else '✗'} {name}" + (f"  ({msg})" if not ok and msg else ""))
    sys.exit(0 if ok else 1)


def cmd_disable(args):
    _registry, _active, adapter, _path = _load_state(args)
    _require_writable_adapter(adapter)
    name = args.disable
    if name not in registry_by_name(_registry) and not args.force:
        sys.exit(
            f"'{name}' steht nicht in der Registry. Ein Entfernen löscht die Konfiguration, "
            "und mcp-select könnte den Server nicht wieder aktivieren. "
            "Mit --force trotzdem entfernen."
        )
    ok, msg = adapter.remove(name)
    print(f"{'−' if ok else '✗'} {name}" + (f"  ({msg})" if not ok and msg else ""))
    sys.exit(0 if ok else 1)


def _apply_selection(adapter, registry, current: set[str], desired: set[str]) -> int:
    by_name = registry_by_name(registry)
    changed = 0
    # Server ausserhalb der Registry werden nie entfernt: mcp-select kennt ihre
    # Konfiguration nicht und könnte sie nicht wiederherstellen.
    unmanaged = sorted((current - desired) - set(by_name))
    if unmanaged:
        print(f"  · nicht in Registry, bleibt aktiv: {', '.join(unmanaged)}")
    for name in sorted((current - desired) & set(by_name)):
        ok, msg = adapter.remove(name)
        print(f"  {'−' if ok else '✗'} {name}" + (f"  ({msg})" if not ok and msg else ""))
        changed += int(ok)
    for name in sorted(desired - current):
        if name not in by_name:
            print(f"  ✗ {name}  (nicht in Registry, übersprungen)")
            continue
        ok, msg = adapter.add(name, by_name[name].json)
        print(f"  {'+' if ok else '✗'} {name}" + (f"  ({msg})" if not ok and msg else ""))
        changed += int(ok)
    return changed


def cmd_toggle(args):
    import questionary

    registry, active, adapter, _path = _load_state(args)
    _require_writable_adapter(adapter)
    choices = [
        questionary.Choice(
            title=f"{s.name:18} {s.description[:80]}",
            value=s.name,
            checked=(s.name in active),
        )
        for s in registry
    ]
    selected = questionary.checkbox(
        "Welche MCP-Server sollen aktiv sein?",
        choices=choices,
        instruction="(Leertaste togglen, Enter bestätigen)",
    ).ask()
    if selected is None:
        print("Abgebrochen.")
        return
    desired = set(selected)
    if _apply_selection(adapter, registry, active, desired) == 0:
        print("Keine Änderungen.")


def cmd_ui(args):
    from .tui import run_tui
    run_tui(args)


def cmd_doctor(args):
    registry, active, _adapter, _path = _load_state(args)
    by_name = registry_by_name(registry)
    console = _console()
    if not active:
        console.print("Kein aktiver MCP — nichts zu prüfen.")
        return
    for name in sorted(active):
        if name not in by_name:
            console.print(f"  [yellow]?[/] {name}  (nicht in Registry — kein Probelauf möglich)")
            continue
        try:
            spec = _json.loads(by_name[name].json)
        except Exception as e:
            console.print(f"  [red]✗[/] {name}  (JSON-Konfig defekt: {e})")
            continue
        kind = spec.get("type")
        if kind == "http":
            console.print(f"  [cyan]i[/] {name}  (HTTP-Transport → {spec.get('url')!r}; manueller Check)")
            continue
        if kind != "stdio":
            console.print(f"  [cyan]i[/] {name}  (Transport '{kind}' — nicht testbar)")
            continue
        cmd = [spec["command"]] + list(spec.get("args", []))
        try:
            r = subprocess.run(
                cmd, capture_output=True, timeout=5,
                env={**os.environ, **(spec.get("env") or {})},
            )
            if r.returncode == 127 or b"command not found" in r.stderr:
                console.print(f"  [red]✗[/] {name}  (Binary fehlt: {cmd[0]})")
            else:
                console.print(f"  [green]✓[/] {name}  ({cmd[0]} startbar)")
        except subprocess.TimeoutExpired:
            console.print(f"  [green]✓[/] {name}  (Server bleibt aktiv — gut)")
        except FileNotFoundError:
            console.print(f"  [red]✗[/] {name}  (Binary nicht gefunden: {cmd[0]})")
        except OSError as e:
            console.print(f"  [red]✗[/] {name}  ({e})")


def cmd_preset_save(args):
    _registry, active, _adapter, _ = _load_state(args)
    preset_mod.save(args.preset_save, active)
    print(f"✓ Preset '{args.preset_save}' gespeichert ({len(active)} Server).")


def cmd_preset_load(args):
    registry, active, adapter, _ = _load_state(args)
    _require_writable_adapter(adapter)
    try:
        desired = preset_mod.load(args.preset_load)
    except FileNotFoundError as e:
        sys.exit(str(e))
    _apply_selection(adapter, registry, active, desired)


def cmd_preset_list(_args):
    names = preset_mod.list_presets()
    if not names:
        print("Keine Presets gespeichert.")
        return
    for n in names:
        print(n)


def cmd_preset_delete(args):
    ok = preset_mod.delete(args.preset_delete)
    print(
        f"{'✓' if ok else '✗'} Preset '{args.preset_delete}'"
        f"{' gelöscht' if ok else ' nicht gefunden'}."
    )


# ─────────────────────────────────────────────────────────────────────────────
# Argument parsing — pure flag style
# ─────────────────────────────────────────────────────────────────────────────

EPILOG = """\
Beispiele:
  mcp-select --info
  mcp-select --list active
  mcp-select --list deactivated
  mcp-select --enable github
  mcp-select --disable ghidra
  mcp-select --toggle
  mcp-select --ui
  mcp-select --describe github
  mcp-select --doctor
  mcp-select --preset-save dev
  mcp-select --preset-load research
  mcp-select --preset-list
  mcp-select --preset-delete old
  mcp-select --agent codex --list active
"""


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="mcp-select",
        description="MCP-Server für agent-CLIs (Claude, Codex, Goose, Gemini) listen und schalten.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=EPILOG,
    )
    p.add_argument("--version", action="version", version=f"mcp-select {__version__}")

    # Modifier flags
    p.add_argument("--registry", metavar="PATH", help="Override-Pfad zur Registry-YAML")
    p.add_argument(
        "--agent", metavar="NAME",
        help="Agent, dessen MCPs verwaltet werden (claude|codex|goose|gemini). "
             "Default: auto-detect.",
    )

    p.add_argument(
        "--force", action="store_true",
        help="Mit --disable: auch einen MCP entfernen, der nicht in der Registry steht",
    )

    # Action flags — exactly one expected
    actions = p.add_mutually_exclusive_group()
    actions.add_argument("--info", action="store_true",
                         help="Erkannte Agents + Registry-Summary")
    actions.add_argument("--list", nargs="?", const="all",
                         choices=["all", "active", "deactivated"], metavar="WHICH",
                         dest="list_filter",
                         help="MCPs auflisten (Default: all)")
    actions.add_argument("--enable", metavar="NAME", help="Einen MCP aktivieren")
    actions.add_argument("--disable", metavar="NAME", help="Einen MCP deaktivieren")
    actions.add_argument("--toggle", action="store_true",
                         help="Interaktive Checkbox-Auswahl")
    actions.add_argument("--ui", action="store_true",
                         help="TUI (Textual) starten")
    actions.add_argument("--describe", metavar="NAME", help="Details zu einem MCP")
    actions.add_argument("--doctor", action="store_true",
                         help="Aktive MCPs anpingen")
    actions.add_argument("--preset-save", metavar="NAME", dest="preset_save",
                         help="Aktuelle Auswahl als Preset speichern")
    actions.add_argument("--preset-load", metavar="NAME", dest="preset_load",
                         help="Preset laden (überschreibt aktive Auswahl)")
    actions.add_argument("--preset-list", action="store_true", dest="preset_list",
                         help="Presets auflisten")
    actions.add_argument("--preset-delete", metavar="NAME", dest="preset_delete",
                         help="Preset löschen")

    return p


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)

    # Dispatch in declaration order (matches help output)
    if args.info:               cmd_info(args)
    elif args.list_filter:      cmd_list(args)
    elif args.enable:           cmd_enable(args)
    elif args.disable:          cmd_disable(args)
    elif args.toggle:           cmd_toggle(args)
    elif args.ui:               cmd_ui(args)
    elif args.describe:         cmd_describe(args)
    elif args.doctor:           cmd_doctor(args)
    elif args.preset_save:      cmd_preset_save(args)
    elif args.preset_load:      cmd_preset_load(args)
    elif args.preset_list:      cmd_preset_list(args)
    elif args.preset_delete:    cmd_preset_delete(args)
    else:                       parser.print_help()


if __name__ == "__main__":
    main()
