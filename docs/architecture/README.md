# Architecture

EvINT is a Python program in layers. The command line loads the settings and
calls the orchestrator, the orchestrator starts the planner, the planner gives
tasks to the agents, and the agents run the tools. Models
only choose and fill in; the code runs everything.


## System Overview

```mermaid
flowchart TD
    Main[main.py] --> CLI[cli]
    CLI --> Orchestrator[core/orchestrator]
    CLI --> Report[core/report]

    Orchestrator --> Settings[config]
    Orchestrator --> Planner[core/ai/planner]
    Planner --> Agents[core/ai/agents]
    Agents --> Tools[core/tools]

    Planner --> Chat[core/ai/chat]
    Agents --> Chat
    Chat --> Models[(Models)]
    Tools --> Services[(Public services)]
```

The boundaries are simple:

- `cli/` parses the arguments, calls the core and prints. It holds no logic,
  so a web interface can reuse the core as it is.
- `core/` does the work. It never prints, never exits and never imports
  `cli/`: it returns models and raises project exceptions.
- `config/` defines and loads the settings. The core uses it, never the
  other way round.
- Inside `core/ai/`, `chat/` is the only code that talks to a model, and a
  model never runs anything itself.


## Project Layout

```text
EverythINT/
    main.py                 Entry point
    pyproject.toml          Dependencies, ruff and mypy settings
    uv.lock
    .env.example            Secrets, copied to .env
    .evint/                 Logs, ignored by git
    reports/                Saved results, ignored by git
    cli/
    config/
        defaults/           The values of EvINT
        user/               Your changes, ignored by git
    core/
    deploy/                 Dockerfile and docker-compose.yml
    docs/
```


## From a Request to the Report

```mermaid
flowchart LR
    Args[Arguments] --> Search[run_search]
    Search --> Planner[Planner.search]
    Planner --> Plan[plan]
    Plan --> Run[agent run]
    Run --> Evaluate[evaluate]
    Evaluate -->|missing| Plan
    Evaluate --> Result[SearchResult]
    Result --> Report[Report]
    Report --> Formats[console, json, csv, stix]
```

1. `cli/commands/search.py` loads the settings, sets up the logs, and calls
   `run_search(request, settings)` of `core/orchestrator.py`.
2. The orchestrator creates the `Planner` with the agents of the registry,
   and the HTTP client the tools share.
3. `Planner.search()` asks its model for a plan: which agent, on which
   target, to find what.
4. Each task runs the loop of its agent (see [Agents](../agents/README.md)),
   one after another.
5. The planner evaluates what the agents found. If something is missing and
   rounds are left, it plans again only that.
6. The result is a `SearchResult`. The command turns it into a `Report`, prints
   it, and saves it with `-f`.

Errors are `EverythINTError` subclasses: `ConfigError` for the settings,
`ModelError` when a model does not answer or not well, `AgentError` when an
agent cannot take its target, and `ToolError` when a service fails.
`main.py` prints them as `error: <message>`. A `ToolError` never reaches it:
the agent sees it as the result of its step and goes on.


## Packages

```text
cli/
    parser.py               The parser and its commands
    options.py              --log-level
    commands/               One module per command: config.py, search.py
config/
    settings.py             Settings: every section, and where values come from
    load.py                 load_settings() and its error messages
    sections/               ai.py, tools.py, log.py, path.py, base.py
    defaults/               evint.toml, ai.toml and tools.toml: the defaults
    user/                   The user's changes, optional
core/
    orchestrator.py         run_search(): the planner, the agents and the client
    exceptions.py           Every project exception
    ai/
        planner.py          Planner: the entry point of the AI
        planning/           The turns of the planner
            models.py       Task, Plan, TaskResult, Evaluation, SearchResult
            plan.py         Plan and plan again
            evaluate.py     Evaluate a round
        agents/
            loop/           The loop every agent follows
                models.py   Agent, Step, AgentResult
                run.py      run(): the phases in order
                context.py  What the phases share
                choose.py   Choose a tool
                params.py   Fill its parameters
                execute.py  Run it
                observe.py  Look at the results
            registry.py     AGENTS: every agent the planner may launch
            domains.py      The domains agent
        chat/
            ask.py          ask(): one answer of a model, validated
            conversation.py A chat that remembers
    tools/
        tool.py             @tool, Tool
        base/               The HTTP client and ToolResult
        domains/            crtsh.py, dns.py, names.py
    report/
        models.py           Report: what a search did and found
        save.py             save_report() and the formats
        formats/            console.py, json.py, csv.py, stix.py
    utils/
        logger.py           The logging setup
```


## Talking to a Model

Every call to a model goes through `ask()` (`core/ai/chat/ask.py`):

1. The answer is a Pydantic class. Its JSON schema goes to the model as the
   response format, so Ollama can only generate valid JSON of that shape.
2. The answer is validated. If it is not valid, the errors are sent back and
   the model tries again, up to `retries` times.
3. An answer cut by `max_tokens` is an error at once: another try would be
   cut at the same point.

The planner and each agent keep one `Conversation`: every prompt only adds
what is new, and Ollama reuses the part it already read.

What a model may choose is limited in the schema itself: the name of a tool
or an agent is an `enum` built for that turn, and the targets and the leads
are checked against the request and the results.


## Adding an Agent

1. Write its tools, if they do not exist (see below).
2. Create `core/ai/agents/<name>.py` with its `AGENT`:

   ```python
   AGENT = Agent(
       name="people",
       description="Finds the public profiles of a person. Its target is a name.",
       tools=(profiles, mentions),
       clean_target=clean_name,
   )
   ```

3. Add it to `AGENTS` in `core/ai/agents/registry.py`.
4. Add `[agents.<name>]` with its model to `config/defaults/ai.toml`.

The planner reads its `description` to decide when to use it.


## Adding a Tool

1. Create a module in `core/tools/<topic>/` with an async function and
   `@tool`, as described in [Tools](../tools/README.md).
2. Add its settings class to `config/sections/tools.py`, and its section to
   `config/defaults/tools.toml`.
3. Add it to the `tools` of the agents that use it.


## Related Pages

- [Agents](../agents/README.md)
- [Tools](../tools/README.md)
- [Reports](../reports/README.md)
- [Development](../development/README.md)
