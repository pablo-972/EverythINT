import ast
from pathlib import Path

import pytest

from config.paths import ROOT_PATH


CORE_PATH = ROOT_PATH / "core"
CONFIG_PATH = ROOT_PATH / "config"
SETTINGS_PATH = CORE_PATH / "settings"

# Interfaces and their frameworks: the core must work without any of them.
INTERFACE_IMPORTS = (
    "argparse",
    "cli",
    "web",
    "typer",
    "click",
    "rich",
    "fastapi",
    "starlette",
    "uvicorn",
)
PROJECT_PACKAGES = (
    "cli",
    "config",
    "core",
)
# What core/settings may import from the project.
SETTINGS_ALLOWED_IMPORTS = (
    "config",
    "core.exceptions",
    "core.settings",
)


def imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif (
            isinstance(node, ast.ImportFrom) and node.module and not node.level
        ):
            modules.add(node.module)

    return modules


def project_imports(path: Path) -> set[str]:
    return {
        module
        for module in imported_modules(path)
        if module.partition(".")[0] in PROJECT_PACKAGES
    }


def is_inside(module: str, package: str) -> bool:
    return module == package or module.startswith(f"{package}.")


def python_files(folder: Path) -> list[Path]:
    return sorted(folder.rglob("*.py"))


def relative_id(path: Path) -> str:
    return str(path.relative_to(ROOT_PATH))


@pytest.mark.parametrize("path", python_files(CORE_PATH), ids=relative_id)
def test_core_does_not_import_interfaces(path: Path) -> None:
    forbidden = sorted(
        module
        for module in imported_modules(path)
        if module.partition(".")[0] in INTERFACE_IMPORTS
    )

    assert not forbidden, f"{path} imports {forbidden}"


@pytest.mark.parametrize("path", python_files(CONFIG_PATH), ids=relative_id)
def test_config_only_imports_config(path: Path) -> None:
    forbidden = sorted(
        module
        for module in project_imports(path)
        if not is_inside(module, "config")
    )

    assert not forbidden, f"{path} imports {forbidden}"


@pytest.mark.parametrize("path", python_files(SETTINGS_PATH), ids=relative_id)
def test_settings_do_not_import_other_core_areas(path: Path) -> None:
    forbidden = sorted(
        module
        for module in project_imports(path)
        if not any(
            is_inside(module, allowed) for allowed in SETTINGS_ALLOWED_IMPORTS
        )
    )

    assert not forbidden, f"{path} imports {forbidden}"
