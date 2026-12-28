# mcp-select

CLI- und TUI-Tool zum Listen, Togglen und Verwalten von MCP-Servern für agent-CLIs (Claude Code, Codex, Goose, Gemini, …).

Warum: Bei jedem Prompt landen die Tool-Schemas **aller aktiven** MCP-Server im System-Prompt. Viele aktive MCPs = viel verbrannter Context, ohne dass das Modell sie überhaupt nutzt. `mcp-select` macht das An-/Ausschalten so leicht wie das Toggling von VS-Code-Extensions.

## Stand und Grenzen (v0.1.0)

- **Schalten funktioniert nur für Claude Code.** Codex, Goose und Gemini werden erkannt, aber nicht verändert.
- **Nur die Benutzerebene.** Verwaltet werden die MCP-Server aus `~/.claude.json` (`--scope user`). Projektbezogene Server (`.mcp.json`) bleiben unberührt.
- **„Deaktivieren" heißt entfernen.** `mcp-select` ruft `claude mcp remove` auf und trägt den Server beim Aktivieren aus der Registry wieder ein. Die Registry ist damit die Quelle der Wahrheit.
- **Server außerhalb der Registry bleiben unangetastet.** `--toggle`, `--preset-load` und die TUI entfernen sie nie. `--disable NAME` lehnt sie ab, solange nicht `--force` angegeben ist, weil sie sich danach nicht wiederherstellen ließen.
- **Änderungen wirken in der Regel erst nach einem Neustart.** Eine laufende Claude-Code-Session liest die Serverliste beim Start.

## Features

- **Agent-Erkennung** — findet Claude Code, Codex, Goose, Gemini (Detect-only für die letzteren in v0.1.0)
- **Listen-Filter** — `--list active|all|deactivated`
- **Schalten** — `--enable NAME` / `--disable NAME`, `--toggle` (interaktive Checkbox), `--ui` (Textual-TUI)
- **Presets** — Selektion als benanntes Profil speichern und später wiederherstellen
- **Doctor** — versucht jeden aktiven MCP-Server zu starten, meldet Fehler
- **Describe** — Details (JSON-Konfig, Voraussetzungen) zu einem MCP
- **Portable** — pures Python (3.10+), XDG-Pfade, läuft auf Linux/macOS

## Installation

```bash
# pipx (empfohlen: isolierte venv, globaler Befehl)
pipx install git+https://github.com/Milkreis/mcp-select

# oder aus einem lokalen Klon, mit Entwicklungswerkzeugen
git clone https://github.com/Milkreis/mcp-select && cd mcp-select
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
```

Danach steht `mcp-select` zur Verfügung. Voraussetzung ist Python 3.10 oder neuer.

## Befehle (Flag-Stil)

Alle Aktionen sind Flags mit `--`. Modifier (`--agent`, `--registry`) sind kombinierbar.

```bash
mcp-select --info                        # Erkannte Agents + Registry-Summary
mcp-select --list                        # Alle bekannten MCPs (= --list all)
mcp-select --list active                 # Nur aktivierte
mcp-select --list deactivated            # Nur deaktivierte
mcp-select --enable filesystem           # Einen MCP aktivieren
mcp-select --disable ghidra              # Einen MCP deaktivieren
mcp-select --toggle                      # Interaktive Checkbox-Auswahl
mcp-select --ui                          # TUI (Textual)
mcp-select --describe github             # Details + JSON-Konfig
mcp-select --doctor                      # Aktive MCPs anpingen
mcp-select --preset-save dev             # Aktuelle Auswahl als Preset speichern
mcp-select --preset-load research        # Preset laden (überschreibt aktive Auswahl)
mcp-select --preset-list                 # Alle Presets
mcp-select --preset-delete old           # Preset löschen
mcp-select --help                        # Hilfe + Beispiele
mcp-select -h                            # Kurzform
mcp-select --version
```

### Modifier

```bash
mcp-select --agent codex --list active   # Bestimmten Agent ansprechen
mcp-select --registry ./my-registry.yml --list
```

| Modifier | Wirkung |
|---|---|
| `--agent NAME` | Override Auto-Detection (`claude` \| `codex` \| `goose` \| `gemini`) |
| `--registry PATH` | Override XDG-Suchpfad für die Registry |
| `--force` | Mit `--disable`: auch einen Server entfernen, der nicht in der Registry steht |
| `--help`, `-h` | Hilfe |
| `--version` | Version |

## Registry

`mcp-select` braucht eine Registry-YAML mit allen bekannten MCPs (Name, Beschreibung, Voraussetzungen, JSON-Konfig). Sucht in dieser Reihenfolge:

1. `--registry PATH` (CLI-Flag)
2. `$MCP_SELECT_REGISTRY` (Umgebungsvariable)
3. `$XDG_CONFIG_HOME/mcp-select/registry.yml` (~/.config/mcp-select/registry.yml)
4. `~/.config/claude-mcp/registry.yml`
5. `/etc/mcp-select/registry.yml`
6. `/etc/claude-mcp-registry.yml`
7. `./registry.yml`

Beispiel siehe [`examples/registry.yml`](examples/registry.yml).

### Format

```yaml
mcp_servers:
  - name: filesystem
    description: "Datei-Zugriff"
    requires: ""                    # optional
    tags: [core]                    # optional
    json: '{"type":"stdio","command":"npx","args":["-y","@modelcontextprotocol/server-filesystem","/path"]}'
  - name: github
    requires: "GitHub PAT"
    json:
      type: http                    # auch als Dict möglich, wird intern stringified
      url: https://api.githubcopilot.com/mcp/
      headers:
        Authorization: "Bearer ..."
```

### Zugangsdaten

Die JSON-Konfiguration eines Servers kann Tokens oder API-Schlüssel enthalten (`env`, `headers`). Eine Registry mit echten Zugangsdaten gehört nicht in ein öffentliches Repository. Dateirechte auf `600` setzen oder die Werte über Umgebungsvariablen einbinden.

## Agents

| Agent | Binary | Config | Status v0.1.0 |
|---|---|---|---|
| Claude Code | `claude` | `~/.claude.json` | ✓ vollständig (read + write via `claude mcp add-json`/`remove`) |
| OpenAI Codex | `codex` | `~/.codex/config.toml` | detect-only (Mutationen TBD) |
| Goose | `goose` | `~/.config/goose/config.yaml` | detect-only |
| Gemini CLI | `gemini` | `~/.gemini/settings.json` | detect-only |

Wenn mehrere installiert sind, wird Claude bevorzugt. Override per `--agent codex` oder `MCP_SELECT_AGENT=codex`. Wenn keiner installiert ist, zeigt `--info` **no agent** an — sinnvoll z.B. wenn ein lokaler LLM-Proxy verwendet wird.

## TUI

`mcp-select --ui` startet eine Textual-basierte UI:

- **↑/↓** — Cursor bewegen
- **Space** — markierten MCP togglen
- **A** — alle aus Registry aktivieren
- **N** — alle Server aus der Registry deaktivieren
- **R** — Daten neu laden
- **Q** — beenden

## Architektur

```
src/mcp_server_selector/
├── cli.py            # argparse (Flag-Stil, mutually-exclusive Action-Gruppe)
├── tui.py            # Textual-App
├── registry.py       # Registry-Laden, MCPServer-Datenklasse
├── config.py         # XDG-Pfad-Discovery
├── presets.py        # Save/Load/List/Delete
└── agents/
    ├── base.py       # AgentAdapter, AgentInfo
    ├── claude.py     # ClaudeAdapter (full)
    ├── codex.py      # CodexAdapter (detect-only)
    ├── goose.py      # GooseAdapter (detect-only)
    ├── gemini.py     # GeminiAdapter (detect-only)
    └── detect.py     # Detection + Auto-Selection
```

Neuer Agent? `AgentAdapter`-Subklasse implementieren (`info`, `enabled_names`, optional `add`/`remove`) und in `agents/detect.py` registrieren.

## Entwicklung

```bash
pip install -e ".[dev]"
pytest
ruff check .
```

## Lizenz

MIT, siehe [LICENSE](LICENSE).
