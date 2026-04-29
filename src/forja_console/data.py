"""Recolección de datos del proyecto forja para la consola."""
from __future__ import annotations

import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ProjectInfo:
    name: str
    arch: str
    root: Path
    package: str
    domain: str
    pipelines: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    migrations_total: int = 0
    has_env: bool = False
    has_docker: bool = False
    plugins: list[str] = field(default_factory=list)


def discover_projects(search_root: Path | None = None) -> list[ProjectInfo]:
    """Busca proyectos forja en el directorio actual y subdirectorios."""
    root = search_root or Path.cwd()
    projects = []

    for toml in sorted(root.rglob("dataforge.toml")):
        try:
            if sys.version_info >= (3, 11):
                import tomllib
            else:
                import tomli as tomllib  # type: ignore

            data = tomllib.loads(toml.read_text())
            proj = data.get("project", {})
            project_root = toml.parent

            pipelines = _list_python_files(project_root / "src" / proj.get("package", "") / "pipelines")
            sources   = _list_python_files(project_root / "src" / proj.get("package", "") / "sources")
            migrations = list((project_root / "migrations").glob("*.sql")) if (project_root / "migrations").is_dir() else []

            projects.append(ProjectInfo(
                name=proj.get("name", toml.parent.name),
                arch=proj.get("type", "etl"),
                root=project_root,
                package=proj.get("package", ""),
                domain=proj.get("category", "generic"),
                pipelines=pipelines,
                sources=sources,
                migrations_total=len(migrations),
                has_env=(project_root / ".env").exists(),
                has_docker=(project_root / "docker-compose.yml").exists(),
            ))
        except Exception:
            continue

    return projects


def _list_python_files(directory: Path) -> list[str]:
    if not directory.is_dir():
        return []
    return [f.stem for f in directory.glob("*.py") if f.stem not in ("__init__", "base")]


def get_installed_plugins() -> list[str]:
    try:
        from importlib.metadata import entry_points
        return [ep.name for ep in entry_points(group="forja.plugins")]
    except Exception:
        return []


def run_pipeline(project: ProjectInfo, pipeline: str) -> tuple[bool, str]:
    """Ejecuta un pipeline y retorna (éxito, output)."""
    src = str(project.root / "src")
    try:
        result = subprocess.run(
            [sys.executable, "-m", f"{project.package}.pipelines.{pipeline}"],
            capture_output=True, text=True, timeout=300,
            env={**__import__("os").environ, "PYTHONPATH": src},
            cwd=str(project.root),
        )
        output = result.stdout + result.stderr
        return result.returncode == 0, output
    except Exception as e:
        return False, str(e)
