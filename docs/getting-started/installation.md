# Installation

EvINT needs its Python dependencies and, with the default configuration, two
local models in Ollama.


## Dependencies

[uv](https://docs.astral.sh/uv/) creates `.venv` and installs the versions of
`uv.lock`:

```bash
uv sync
```

Activate the virtual environment that it creates:

```bash
source .venv/bin/activate
```

Every command of these pages runs with it active, as `python main.py`.

The development tools (ruff and mypy) are in the `dev` group, which `uv sync`
installs too.


## Models

By default the planner uses `qwen2.5:3b` and the `domains` agent
`qwen3.5:2b`, both through a local [Ollama](https://ollama.com). Install
Ollama, then pull them:

```bash
ollama pull qwen2.5:3b
```

```bash
ollama pull qwen3.5:2b
```

Both are small enough for a CPU, where they work, slowly. With a GPU, or
with more memory, bigger models answer better: change them in `ai.toml`, see
[Configuration](configuration.md#models).

Any provider that [LiteLLM](https://docs.litellm.ai/docs/providers) supports
works too, hosted ones included. Their API keys go in `.env`.


## Docker

`deploy/` has a `Dockerfile` and a `docker-compose.yml` with EvINT, Ollama and
Neo4j. Neo4j is not used yet, but it needs its password in `.env`:

```bash
cp .env.example .env
```

Start the services, from the project folder:

```bash
docker compose -f deploy/docker-compose.yml --env-file .env up -d
```

Pull the models inside the Ollama container:

```bash
docker compose -f deploy/docker-compose.yml --env-file .env exec ollama ollama pull qwen2.5:3b
```

```bash
docker compose -f deploy/docker-compose.yml --env-file .env exec ollama ollama pull qwen3.5:2b
```

Run a command:

```bash
docker compose -f deploy/docker-compose.yml --env-file .env run --rm app config check
```

The container has the defaults of `config/defaults/`, reads your changes from
`config/user/` of the project, and keeps its logs in a volume.


## Related Pages

- [Configuration](configuration.md)
- [Troubleshooting](../troubleshooting/README.md)
