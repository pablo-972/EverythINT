import ast
from pathlib import Path

import pytest

from core.config.paths import ROOT_PATH


CORE_PATH = ROOT_PATH / "core"
CONFIG_PATH = CORE_PATH / "config"

# What core/config may import from the core: itself and the exceptions.
CONFIG_ALLOWED_CORE_MODULES = (
    "config",
    "exceptions",
)

# Interfaces and their frameworks: the core must work without any of them.
FORBIDDEN_IMPORTS = (
    "cli",
    "web",
    "typer",
    "click",
    "rich",
    "fastapi",
    "starlette",
    "uvicorn",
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


def is_core_area_outside_config(module: str) -> bool:
    parts = module.split(".")
    if len(parts) < 2 or parts[0] != "core":
        return False

    return parts[1] not in CONFIG_ALLOWED_CORE_MODULES


def is_forbidden(module: str) -> bool:
    root = module.partition(".")[0]
    return root in FORBIDDEN_IMPORTS


@pytest.mark.parametrize(
    "path",
    sorted(CORE_PATH.rglob("*.py")),
    ids=lambda path: str(path.relative_to(ROOT_PATH)),
)
def test_core_does_not_import_interfaces(path: Path) -> None:
    forbidden = sorted(filter(is_forbidden, imported_modules(path)))

    assert not forbidden, f"{path} imports {forbidden}"


@pytest.mark.parametrize(
    "path",
    sorted(CONFIG_PATH.rglob("*.py")),
    ids=lambda path: str(path.relative_to(ROOT_PATH)),
)
def test_config_does_not_import_other_core_areas(path: Path) -> None:
    modules = imported_modules(path)
    forbidden = sorted(filter(is_core_area_outside_config, modules))

    assert not forbidden, f"{path} imports {forbidden}"
