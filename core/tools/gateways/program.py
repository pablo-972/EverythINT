import asyncio
import os
import shutil
from dataclasses import dataclass
from pathlib import Path

from config.paths import BIN_PATH, TOOLS_PATH
from config.settings import ENV_PREFIX
from core.exceptions import ToolError


@dataclass(frozen=True)
class ProgramRun:
    """What a program wrote, line by line, and why it did not end well."""

    lines: list[str]
    error: str | None = None


def find_program(name: str) -> Path | None:
    """In .evint/bin, where setup/ puts it, or else in the PATH, as in
    Docker."""
    path = BIN_PATH / _get_file_name(name)
    if path.is_file():
        return path

    found = shutil.which(name)
    if found is None:
        return None

    return Path(found)


async def run_program(
    name: str,
    args: list[str],
    *,
    max_seconds: float,
) -> ProgramRun:
    """Run it without a shell, with .evint/tools/<name> as its home folder,
    so that what it writes stays there. Past max_seconds it is stopped, and
    the lines it wrote until then are kept."""
    path = find_program(name)
    if path is None:
        raise ToolError(f"{name} is not installed: run setup/install.sh")

    home = TOOLS_PATH / name
    home.mkdir(parents=True, exist_ok=True)
    process = await asyncio.create_subprocess_exec(
        path,
        *args,
        stdin=asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        cwd=home,
        env=_build_env(home),
    )
    lines: list[str] = []
    try:
        async with asyncio.timeout(max_seconds):
            code, errors = await _read(process, lines)
    except TimeoutError:
        return ProgramRun(lines, f"stopped after {max_seconds:g} seconds")
    finally:
        if process.returncode is None:
            process.kill()
            await process.wait()

    if code != 0:
        return ProgramRun(lines, _describe_exit(code, errors))

    return ProgramRun(lines)


async def _read(
    process: asyncio.subprocess.Process,
    lines: list[str],
) -> tuple[int, str]:
    """Its lines into lines as they come, then its exit code and what it
    wrote to stderr. Both are read at once, or a full stderr would stop
    it."""
    stdout = process.stdout
    stderr = process.stderr
    if stdout is None or stderr is None:
        raise RuntimeError("the program was started without pipes")

    async with asyncio.TaskGroup() as group:
        errors = group.create_task(stderr.read())
        async for line in stdout:
            text = line.decode("utf-8", errors="replace").strip()
            if text:
                lines.append(text)

    code = await process.wait()
    return code, errors.result().decode("utf-8", errors="replace")


def copy_environment() -> dict[str, str]:
    """The environment of EvINT without its own variables, which may hold
    keys."""
    env = {}
    for key, value in os.environ.items():
        if not key.startswith(ENV_PREFIX):
            env[key] = value

    return env


def _get_file_name(name: str) -> str:
    # Windows only runs it with its extension.
    if os.name == "nt":
        return f"{name}.exe"

    return name


def _build_env(home: Path) -> dict[str, str]:
    """The one of EvINT, without its variables, and with home as the home
    folder on every system."""
    env = copy_environment()
    env["HOME"] = str(home)
    env["USERPROFILE"] = str(home)
    # Programs add their own name to it, so their config lands in home.
    env["XDG_CONFIG_HOME"] = str(TOOLS_PATH)
    env["APPDATA"] = str(TOOLS_PATH)
    return env


def _describe_exit(code: int, errors: str) -> str:
    """Its last line on stderr, which says why, or else its exit code."""
    for line in reversed(errors.splitlines()):
        if line.strip():
            return line.strip()

    return f"exit code {code}"
