# Getting Started

This section explains how to install EvINT, configure its models and tools,
and run a search.


## Workflow

```mermaid
flowchart LR
    Install[uv sync] --> Models[ollama pull]
    Models --> Config[config check]
    Config --> Search[search]
    Search --> Report[Terminal and reports/]
```

Installing and pulling the models is done once. After that, each question is
one `search`.


## Requirements

| Requirement | Why |
| --- | --- |
| Python 3.12 or later | The type syntax and `tomllib` |
| [uv](https://docs.astral.sh/uv/) | Installs the dependencies from `uv.lock`, once |
| [Ollama](https://ollama.com) | Runs the default models locally |
| Internet access | The tools ask public services, such as crt.sh and DNS over HTTPS |
| Docker | Only to run EvINT in containers |

A machine without a GPU works, but each answer of a model takes seconds. See
[Installation](installation.md) for the models and their sizes.


## Running EvINT

EvINT is not installed: it runs from its folder, through `main.py`, with its
virtual environment active:

```bash
source .venv/bin/activate
```

```bash
python main.py --help
```

| Command | What it does |
| --- | --- |
| `config check` | Validates the configuration and says which files it read |
| `config show` | Prints the configuration in use as JSON, with secrets masked |
| `search "<request>"` | Plans the request, runs the agents and shows the result |

See [Command Line](cli.md) for every option.


## Pages

- [Installation](installation.md)
- [Configuration](configuration.md)
- [Command Line](cli.md)
