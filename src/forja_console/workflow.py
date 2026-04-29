"""Dashboard de proyecto — sin bloqueos, sin separadores navegables."""
from __future__ import annotations

import subprocess
from pathlib import Path

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import Footer, Header, Label, ListItem, ListView, Log, Static
from textual import work

from forja_console.data import ProjectInfo

ARCH_LABEL = {
    "etl":        "ETL Pipeline",
    "hexagonal":  "Hexagonal",
    "ml":         "ML Pipeline",
    "lakehouse":  "Lakehouse",
    "streaming":  "Streaming Kafka",
    "infra":      "Infraestructura",
}

DOMAIN_LABEL = {
    "health":         "Salud / Epidemiología",
    "finance":        "Finanzas",
    "logistics":      "Logística",
    "ecommerce":      "E-Commerce",
    "education":      "Educación",
    "climate":        "Clima",
    "social_science": "Ciencias Sociales",
    "bioinformatics": "Bioinformática",
    "generic":        "Genérico",
}

# Solo acciones reales — sin separadores como ListItem
ACTIONS_BASE = [
    ("doctor",       "⚕  Diagnóstico del proyecto"),
    ("migrate-dry",  "👁  Ver migraciones pendientes"),
    ("migrate",      "⬆  Aplicar migraciones"),
    ("add-source",   "+  Agregar source"),
    ("add-pipeline", "+  Agregar pipeline"),
    ("cicd",         "⚙  Estado CI/CD"),
]


class ActionItem(ListItem):
    def __init__(self, action_id: str, label: str) -> None:
        super().__init__()
        self.action_id = action_id
        self._label = label

    def compose(self) -> ComposeResult:
        yield Label(f"  {self._label}")


class WorkflowScreen(Screen):

    CSS = """
    Screen { background: $surface; }
    #header-box {
        height: 3;
        border: solid $primary;
        margin: 0 1;
        padding: 0 1;
    }
    #left  { width: 38%; border-right: solid $primary; padding: 0; }
    #right { width: 62%; }
    #action-list { height: 100%; margin: 0; }
    ActionItem { height: 3; padding: 0 1; }
    ActionItem:hover { background: $boost; }
    ActionItem.-selected { background: $accent 30%; }
    #output { border: solid $primary; margin: 1; height: 100%; }
    .group-label { color: $text-muted; padding: 1 1 0 1; height: 2; }
    """

    BINDINGS = [
        Binding("escape", "app.pop_screen", "← Proyectos"),
        Binding("q",      "app.quit",       "Salir"),
    ]

    def __init__(self, project: ProjectInfo) -> None:
        super().__init__()
        self.project = project

    def compose(self) -> ComposeResult:
        p      = self.project
        arch   = ARCH_LABEL.get(p.arch,   p.arch)
        domain = DOMAIN_LABEL.get(p.domain, p.domain)
        ci     = "✓ CI" if (p.root / ".github/workflows/ci.yml").exists() else "— CI"
        rel    = "✓ Release" if (p.root / ".github/workflows/release.yml").exists() else "— Release"

        yield Header(show_clock=True)
        yield Static(
            f"  [bold]{p.name}[/bold]   "
            f"[dim]{arch}  •  {domain}  •  {p.package}  •  {ci}  {rel}[/dim]",
            id="header-box",
        )

        with Horizontal():
            with Vertical(id="left"):
                # Pipelines primero
                if p.pipelines:
                    yield Static("Pipelines", classes="group-label")
                    pipe_items = [ActionItem(f"run:{pp}", f"▶  Ejecutar  {pp}") for pp in p.pipelines]
                else:
                    pipe_items = []
                yield Static("Acciones", classes="group-label")
                all_items = pipe_items + [ActionItem(aid, lbl) for aid, lbl in ACTIONS_BASE]
                yield ListView(*all_items, id="action-list")

            with Vertical(id="right"):
                yield Log(id="output", highlight=True)

        yield Footer()

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        item = event.item
        if not isinstance(item, ActionItem):
            return
        action_id = item.action_id
        log = self.query_one("#output", Log)
        log.clear()

        if action_id.startswith("run:"):
            pipeline = action_id.split(":", 1)[1]
            log.write_line(f"▶ Ejecutando: {pipeline}\n")
            self._exec(["run", pipeline], log)

        elif action_id == "doctor":
            log.write_line("⚕ Diagnosticando...\n")
            self._exec(["doctor"], log)

        elif action_id == "migrate-dry":
            log.write_line("👁 Migraciones pendientes:\n")
            self._exec(["migrate", "--dry-run"], log)

        elif action_id == "migrate":
            log.write_line("⬆ Aplicando migraciones...\n")
            self._exec(["migrate"], log)

        elif action_id == "add-source":
            log.write_line("Abrí una terminal y ejecutá:\n")
            log.write_line(f"  cd {self.project.root}")
            log.write_line("  dfg add source <nombre>")

        elif action_id == "add-pipeline":
            log.write_line("Abrí una terminal y ejecutá:\n")
            log.write_line(f"  cd {self.project.root}")
            log.write_line("  dfg add pipeline <nombre>")

        elif action_id == "cicd":
            self._show_cicd(log)

    @work(thread=True)
    def _exec(self, args: list[str], log: Log) -> None:
        """Ejecuta dfg en un hilo separado para no bloquear la UI."""
        try:
            result = subprocess.run(
                ["dfg"] + args,
                capture_output=True, text=True, timeout=120,
                cwd=str(self.project.root),
            )
            output = (result.stdout + result.stderr).strip()
            self.app.call_from_thread(log.write_line, output)
            status = "✓ Completado" if result.returncode == 0 else "✗ Error"
            self.app.call_from_thread(log.write_line, f"\n{status}")
        except Exception as e:
            self.app.call_from_thread(log.write_line, f"Error: {e}")

    def _show_cicd(self, log: Log) -> None:
        p   = self.project
        ci  = p.root / ".github" / "workflows" / "ci.yml"
        rel = p.root / ".github" / "workflows" / "release.yml"
        log.write_line("─── CI/CD ───────────────────────\n")
        log.write_line(f"ci.yml      : {'✓ presente' if ci.exists() else '✗ no encontrado'}")
        log.write_line(f"release.yml : {'✓ presente' if rel.exists() else '✗ no encontrado'}")
        if rel.exists():
            log.write_line("\nPara publicar una nueva versión:")
            log.write_line("  git tag v0.x.x")
            log.write_line("  git push --tags")
        try:
            r = subprocess.run(
                ["git", "describe", "--tags", "--abbrev=0"],
                capture_output=True, text=True, cwd=str(p.root),
            )
            log.write_line(f"\nÚltimo tag: {r.stdout.strip() or 'sin tags'}")
        except Exception:
            pass
