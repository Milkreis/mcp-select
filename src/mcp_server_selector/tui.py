"""Textual-based TUI for mcp-select."""

from __future__ import annotations

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.widgets import DataTable, Footer, Header, Static

from .agents import pick_active
from .config import discover_registry
from .registry import load_registry, registry_by_name


class MCPSelectApp(App):
    CSS = """
    DataTable { height: 1fr; }
    #status { dock: bottom; height: 1; background: $boost; color: $text; padding: 0 1; }
    """

    BINDINGS = [
        Binding("space", "toggle", "Toggle"),
        Binding("a", "enable_all", "Enable all"),
        Binding("n", "disable_all", "Disable all"),
        Binding("r", "refresh", "Reload"),
        Binding("q", "quit", "Quit"),
    ]

    def __init__(self, args):
        super().__init__()
        self.args = args
        self.registry = []
        self.active = set()
        self.adapter = None

    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        with Vertical():
            yield DataTable(zebra_stripes=True, cursor_type="row")
            yield Static("", id="status")
        yield Footer()

    def on_mount(self):
        self.title = "MCP Server Selector"
        table = self.query_one(DataTable)
        table.add_columns("MCP-Server", "Status", "Beschreibung")
        self._reload()

    def _reload(self):
        try:
            reg_path = discover_registry(self.args.registry)
        except FileNotFoundError as e:
            self._set_status(f"[red]{e}[/]")
            return
        self.registry = load_registry(reg_path)
        self.adapter = pick_active(self.args.agent)
        self.active = self.adapter.enabled_names() if self.adapter else set()
        table = self.query_one(DataTable)
        table.clear()
        for s in self.registry:
            is_on = s.name in self.active
            status = "[green]✓ aktiv[/]" if is_on else "[dim]· aus[/]"
            table.add_row(s.name, status, s.description or "—", key=s.name)
        self._update_status()

    def _set_status(self, text: str):
        self.query_one("#status", Static).update(text)

    def _update_status(self):
        agent = self.adapter.info().display if self.adapter else "no agent"
        self._set_status(
            f"Agent: [cyan]{agent}[/]   "
            f"Aktiv: {len(self.active)} / {len(self.registry)}   "
            f"[dim]Space toggle · A enable-all · N disable-all · R reload · Q quit[/]"
        )

    def action_toggle(self):
        if not self.adapter or not self.adapter.info().supported:
            self._set_status("[yellow]Kein schreibbarer Agent ausgewählt.[/]")
            return
        table = self.query_one(DataTable)
        row = table.cursor_row
        if row is None or row < 0 or row >= len(self.registry):
            return
        s = self.registry[row]
        if s.name in self.active:
            ok, msg = self.adapter.remove(s.name)
            note = "deaktiviert" if ok else f"Fehler: {msg}"
        else:
            ok, msg = self.adapter.add(s.name, s.json)
            note = "aktiviert" if ok else f"Fehler: {msg}"
        self._reload()
        try:
            table.move_cursor(row=row)
        except Exception:
            pass
        self._set_status(f"{s.name}: {note}")

    def action_enable_all(self):
        if not self.adapter or not self.adapter.info().supported:
            return
        by_name = registry_by_name(self.registry)
        for name, s in by_name.items():
            if name not in self.active:
                self.adapter.add(name, s.json)
        self._reload()

    def action_disable_all(self):
        if not self.adapter or not self.adapter.info().supported:
            return
        # Nur Server aus der Registry: alles andere liesse sich nicht wiederherstellen.
        managed = set(registry_by_name(self.registry))
        for name in sorted(self.active & managed):
            self.adapter.remove(name)
        self._reload()

    def action_refresh(self):
        self._reload()


def run_tui(args):
    MCPSelectApp(args).run()
