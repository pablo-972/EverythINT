<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/media/evint-dark.svg">
    <img src="docs/media/evint-light.svg" alt="EvINT" width="140">
  </picture>
</p>

<h1 align="center">EverythINT</h1>

<p align="center">
  Ask in your own words, and AI agents search public sources for you.
</p>

<br>

EverythINT (EvINT) is an AI-driven intelligence tool. You write what you want
to find, a planner splits it into tasks, and agents run the tools that find
it. The models only choose and fill in; the code runs every tool, and a model
never gets a shell.

It is a Python command line tool that runs local models through Ollama, and
nothing in it costs money. The results are shown in the terminal and can be
saved as JSON, CSV or STIX 2.1.


## What EvINT Solves

Most OSINT tools run their modules on a target and return everything they
find. Choosing the right tools, chaining them (first the subdomains, then
their DNS records) and keeping what matters for your question is left to you.

EvINT turns that into one request:

1. Write what you want: `"all the IP addresses of the subdomains of example.com"`.
2. The planner gives a task to each agent that fits.
3. Each agent chooses its tools, follows the leads in what it finds, and stops
   when none is left.
4. The planner checks what the agents found, and plans again what is missing.
5. You get the answer, everything that was found, and why each tool was run.


## Main Features

| Area | Capabilities |
| --- | --- |
| Requests | In natural language: the planner chooses the agents, their targets and what each one looks for |
| Agents | One loop for every agent: choose a tool, fill its parameters, run it, follow the leads |
| Tools | Async functions with `@tool`: their docstring and parameter types are what the model sees |
| Models | Any provider that LiteLLM supports; local Ollama models by default |
| Reliability | Every answer of a model follows a JSON schema and is validated; invalid ones are sent back with the errors |
| Safety | Targets and leads are checked against the results, and fetched content is data, never instructions |
| Reports | Terminal, JSON, CSV and STIX 2.1 |
| Configuration | TOML files validated when loaded, with clear errors for unknown keys |


## Architecture Overview

```mermaid
flowchart LR
    Request[Request] --> Planner[Planner]
    Planner --> Agents[Agents]
    Agents --> Tools[Tools]
    Tools --> Services[(Public services)]
    Agents --> Planner
    Planner --> Report[Report]
    Report --> Output[Terminal, JSON, CSV, STIX]
```

The code is split into a few folders:

- `cli/`: the commands and their arguments.
- `config/`: the settings, their defaults in `config/defaults/`, and your
  changes in `config/user/`.
- `core/ai/`: the planner, the agents and their loop, and the chat with the
  models.
- `core/tools/`: one module per tool, grouped by topic.
- `core/report/`: the report of a search, and its formats.
- `core/setup/`: what EvINT needs before a search, such as the models of
  Ollama.


## Quick Start

`setup/install.sh` (or `setup/install.ps1` on Windows) does the steps up to
the models in one go. By hand, create a virtual environment, activate it,
and install the dependencies:

```bash
python3 -m venv .venv
```

```bash
source .venv/bin/activate
```

```bash
pip install -r requirements.txt
```

Install [Ollama](https://ollama.com) and pull the models of the planner and
the agents, those of `ai.toml`:

```bash
python main.py models pull
```

Check the configuration:

```bash
python main.py config check
```

Search:

```bash
python main.py search "all the IP addresses of the subdomains of example.com"
```

Save the result too, here as JSON in `reports/`:

```bash
python main.py search "the mail servers of example.com" -f json
```


## Documentation

- [Getting Started](docs/getting-started/README.md)
- [Architecture](docs/architecture/README.md)
- [Agents](docs/agents/README.md)
- [Tools](docs/tools/README.md)
- [Reports](docs/reports/README.md)
- [Development](docs/development/README.md)
- [Troubleshooting](docs/troubleshooting/README.md)
- [Roadmap](docs/roadmap/README.md)


## License

EvINT is licensed under the GNU Affero General Public License v3.0. See
[LICENSE](LICENSE).
