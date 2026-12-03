# EverythINT (EvINT)

AI-driven all-source intelligence: OSINT, SOCMINT, FININT and breach
exposure in one tool. Small and large language models act as agents that
pick tools, fill their parameters, extract entities and write the report.
The orchestrator runs everything; models never get shell access.

Status: starting. There is the configuration and `ask()`
(`core/ai/ask.py`), which asks a model and returns a validated object, two
tools (crt.sh and DNS) and one agent (`domains`) that uses them.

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
| `ai.example.toml` | `ai.toml` | Model providers, and the model of each agent |

Secrets (API keys, passwords) go in `.env`.

## Usage

EvINT runs from the project folder through `main.py`; it is not
installed:

```bash
uv run main.py config check
```

The `domains` agent chooses its tools, fills their parameters and looks at the
results, until it can answer the request. By default it needs `ollama pull qwen2.5:3b`:

```bash
uv run main.py agent domains example.com "which are test servers"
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
```
