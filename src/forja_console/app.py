"""forja-console — una columna, foco claro, sin sorpresas."""
from __future__ import annotations

from pathlib import Path

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.screen import ModalScreen
from textual.widgets import Footer, Header, Input, Label, ListItem, ListView, Static

from forja_console.data import ProjectInfo, discover_projects
from forja_console.workflow import WorkflowScreen

ARCH_ICON = {
    "etl": "⚙", "hexagonal": "⬡", "ml": "◈",
    "lakehouse": "▲", "streaming": "⚡", "infra": "⚒",
}
DOMAIN_LABEL = {
    "health": "Salud", "finance": "Finanzas", "logistics": "Logística",
    "ecommerce": "E-Commerce", "education": "Educación", "climate": "Clima",
    "social_science": "Ciencias Sociales", "bioinformatics": "Bioinformática",
    "generic": "Genérico",
}


# ─── Modal: nuevo proyecto ─────────────────────────────────────────────────────

class NewProjectModal(ModalScreen):
    """Pide el nombre y abre un terminal nuevo con dfg init."""

    CSS = """
    NewProjectModal { align: center middle; }
    #dialog {
        width: 56; height: auto;
        border: solid $primary;
        background: $surface;
        padding: 1 2;
    }
    Input { margin: 1 0; }
    """

    BINDINGS = [Binding("escape", "app.pop_screen", "Cancelar")]

    def __init__(self, search_root: Path) -> None:
        super().__init__()
        self.search_root = search_root

    def compose(self) -> ComposeResult:
        with Static(id="dialog"):
            yield Label("[bold]Nuevo proyecto forja[/bold]\n")
            yield Label("Nombre del proyecto:")
            yield Input(placeholder="ej: analisis_ventas, detector_fraude...", id="name")
            yield Label("\n[dim]Enter = abrir terminal con dfg init  ·  Escape = cancelar[/dim]")

    def on_input_submitted(self, event: Input.Submitted) -> None:
        name = event.value.strip()
        if not name:
            return
        import shlex
        import subprocess
        cmd = f"cd {shlex.quote(str(self.search_root))} && dfg init {shlex.quote(name)}"
        subprocess.Popen([
            "osascript", "-e",
            f'tell application "Terminal" to do script "{cmd}"',
        ])
        self.app.pop_screen()
        self.app.notify(f"Terminal abierto — seguí el wizard para '{name}'")


# ─── Pantalla 1: lista de proyectos ───────────────────────────────────────────

class ProjectItem(ListItem):
    def __init__(self, project: ProjectInfo) -> None:
        super().__init__()
        self.project = project

    def compose(self) -> ComposeResult:
        p = self.project
        env = "[green]✓[/green]" if p.has_env else "[yellow]⚠ sin .env[/yellow]"
        ci = "[green]CI[/green]" if (p.root / ".github/workflows/ci.yml").exists() else "[dim]sin CI[/dim]"
        yield Label(
            f"  {ARCH_ICON.get(p.arch, '○')}  [bold]{p.name}[/bold]  "
            f"[dim]{p.arch} · {DOMAIN_LABEL.get(p.domain, p.domain)} · "
            f"{len(p.pipelines)} pipelines · {env} · {ci}[/dim]"
        )


class ProjectSelector(Screen):
    BINDINGS = [
        Binding("q", "app.quit",    "Salir"),
        Binding("n", "new_project", "Nuevo proyecto"),
        Binding("r", "refresh",     "Refrescar"),
    ]

    def __init__(self, projects: list[ProjectInfo], root: Path) -> None:
        super().__init__()
        self.projects = projects
        self.root = root

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        n = len(self.projects)
        yield Static(
            f"\n  [bold]forja console[/bold]   "
            f"[green]{n} proyecto{'s' if n != 1 else ''}[/green]   "
            f"[dim]↑↓ navegar · Enter abrir · N nuevo · R refrescar · Q salir[/dim]\n"
        )
        if not self.projects:
            yield Static(
                "\n  [yellow]Sin proyectos forja aquí.[/yellow]\n\n"
                "  Creá uno en la terminal:  [dim]dfg init mi_proyecto[/dim]\n"
            )
        else:
            yield ListView(*[ProjectItem(p) for p in self.projects], id="projects")
        yield Footer()

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        if hasattr(event.item, "project"):
            self.app.push_screen(WorkflowScreen(event.item.project))

    def action_new_project(self) -> None:
        self.app.push_screen(NewProjectModal(self.root))

    def action_refresh(self) -> None:
        self.app.pop_screen()
        projects = discover_projects(self.root)
        self.app.push_screen(ProjectSelector(projects, self.root))


# ─── App principal ─────────────────────────────────────────────────────────────

class ForjaConsole(App):
    TITLE = "forja console"

    def __init__(self, search_root: Path | None = None) -> None:
        super().__init__()
        self.search_root = search_root or Path.cwd()

    def on_mount(self) -> None:
        projects = discover_projects(self.search_root)
        self.push_screen(ProjectSelector(projects, self.search_root))


def main() -> None:
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--path", type=Path, default=None)
    args = p.parse_args()
    ForjaConsole(search_root=args.path).run()


if __name__ == "__main__":
    main()
