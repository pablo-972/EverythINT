# EverythINT (EvINT)

AI-driven all-source intelligence: OSINT, SOCMINT, FININT and breach
exposure in one tool. Small and large language models act as agents that
pick tools, fill their parameters, extract entities and write the report.
The orchestrator runs everything; models never get shell access.

Status: phase 1. Single tools work (`tool`); `scan` is not functional yet.

## Setup

```bash
uv sync
cp .env.example .env
```

EvINT works without any config file. To change something, copy its example
in `config/user/` and edit the copy, which git ignores:

| Example | Copy | Holds |
| --- | --- | --- |
| `evint.example.toml` | `evint.toml` | General options: log, database |
| `tools.example.toml` | `tools.toml` | Tools, network and Tor |
| `ai.example.toml` | `ai.toml` | Model, providers, investigation limits |

Secrets (API keys, passwords) go in `.env`.

## Usage

EvINT runs from the project folder through `main.py`; it is not
installed:

```bash
uv run main.py config check
```

```bash
uv run main.py tool crtsh example.com
```

```bash
uv run main.py scan example.com --purpose "..." --legal-basis "..."
```

## Docker

```bash
docker compose -f deploy/docker-compose.yml --env-file .env up -d
```

```bash
docker compose -f deploy/docker-compose.yml --env-file .env run --rm app config check
```

## Development

The checks leave no cache in the project:

```bash
export PYTHONPYCACHEPREFIX="${TMPDIR:-/tmp}/pycache"
uv run ruff check --no-cache .
uv run ruff format --no-cache --check .
uv run mypy
uv run pytest
```
