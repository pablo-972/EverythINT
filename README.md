# EverythINT (EvINT)

AI-driven all-source intelligence: OSINT, SOCMINT, FININT and breach
exposure in one tool. Small and large language models act as agents that
pick tools, fill their parameters, extract entities and write the report.
The orchestrator runs everything; models never get shell access.

Status: phase 1, milestone 1 (skeleton). `scan` is not functional yet.

## Setup

```bash
uv sync
cp evint.example.toml evint.toml
cp .env.example .env
```

## Usage

EvINT runs from the project folder through `main.py`; it is not
installed:

```bash
uv run main.py config check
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
