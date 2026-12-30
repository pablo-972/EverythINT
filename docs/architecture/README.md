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

    Planner --> Chat[core/ai/chat.py]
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
- Inside `core/ai/`, `chat.py` is the only code that talks to a model, and a
  model never runs anything itself.


## Project Layout

```text
EverythINT/
    main.py                 Entry point
    requirements.txt        Dependencies
    requirements-dev.txt    The same, plus ruff, mypy and pytest
    pyproject.toml          ruff, mypy and pytest settings
    .env.example            Secrets, copied to .env
    .evint/                 Logs, the cache, the memory and the full report of
                            every search, ignored by git
    reports/                The results saved with -f, ignored by git
    cli/
    config/
        defaults/           The values of EvINT
        user/               Your changes, ignored by git
    core/
    setup/                  install.sh and install.ps1
    tests/                  The same folders as the code, one file per module
    deploy/                 Dockerfile.evint, Dockerfile.ollama and
                            docker-compose.yml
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
   the `ToolRunner` that runs the tools (with the `Network` and the `Browser`
   they share and the `ToolCache` of their results), the `Memory` of what the
   models saw in them, and the `AgentRunner` that runs the agents with all of it.
3. `Planner.search()` asks its model for a plan: which agent, on which
   target, to find what.
4. Each task runs the loop of its agent (see [The Loop of an Agent](../ai/loop/README.md)),
   one after another.
5. The planner evaluates what the agents found. If something is missing and
   rounds are left, it plans again only that.
6. The result is a `SearchResult`. The command turns it into a `Report` with
   `build_report()`, prints it with `render_report()` (`cli/console/report.py`),
   saves it with `-f`, and always saves it as JSON in `.evint/searches/`.

Errors are `EverythINTError` subclasses: `ConfigError` for the settings,
`ModelError` when a model does not answer or not well, `ReportError` when a
report cannot be saved, and `ToolError` when a service fails.
`main.py` prints them as `error: <message>`. A `ToolError` never reaches it:
the agent sees it as the result of its step and goes on.


## Packages

```text
cli/
    parser.py               The parser and its commands
    options.py              --log-level
    commands/               One module per command: config.py,
                            models.py, search.py
    console/                What shows in a terminal, with rich: report.py
                            (the report) and logs.py (the logs)
config/
    settings.py             Settings: every section, and where values come from
    load.py                 load_settings() and its error messages
    paths.py                Where the files of EvINT are
    exceptions.py           EverythINTError, the base of all, and ConfigError
    sections/               ai.py, tools.py, log.py, cache.py, base.py
    defaults/               evint.toml, ai.toml and tools.toml: the defaults
    user/                   The user's changes, optional
core/
    orchestrator.py         run_search(): the planner, the agents, the network
                            and the database
    exceptions.py           The exceptions of the models, agents and tools
    models/                 What several packages share. What only one uses
                            stays in it
        results.py          Item, Params and ToolResult: what a tool takes and
                            gives
        findings.py         Finding: a result, new or remembered, and what a
                            model saw in it
        search.py           SearchResult, with its tasks, what each agent
                            answered and the evaluations
    ai/
        planner.py          Planner: the entry point of the AI
        planning/           The turns of the planner
            plan.py         Plan and plan again
            evaluate.py     Evaluate a round
        agents/
            agent.py        Agent: its tools and what it takes
            registry.py     AGENTS: every agent the planner may launch
            runner.py       AgentRunner: runs an agent on a target
            turns/          The turns of one run
                loop.py     AgentLoop: takes the turns until it is done
                context.py  What the turns share
                choose.py   Choose a tool and fill its parameters
                observe.py  Look at the results
        chat.py             Chat: talks to a model and remembers
        ollama_models.py    Pulls and removes the models of Ollama
    tools/
        tool.py             Tool and @tool
        schema.py           Reads a tool function: its description and params
        runner.py           ToolRunner: runs a tool, or takes it from the cache
        gateways/           How a tool reaches the outside
            network.py      Network: all the HTTP of the tools
            resolver.py     ask_dns(): DNS over HTTPS
            browser.py      Browser: Chromium with a window, for real pages
            program.py      find_program(), run_program(): programs, such as
                            subfinder
        domains/            domain.py, crtsh.py, subfinder.py, dns.py,
                            whois.py
        ips/                address.py, ip_whois.py, reverse_dns.py
        dorks/              filters.py, dork.py, google.py, web_search.py
    report/
        models.py           Report: what a search did and found
        build.py            build_report(): a Report from a SearchResult
        save.py             ReportFormat, FORMATS and save_report()
        formats/            json.py, csv.py, stix.py
    db/
        database.py         open_db() and the tables, with SQLAlchemy
        cache.py            ToolCache: the results of the tools, used again
        memory.py           Memory: what the models saw in those results
    utils/
        lists.py            unique() and sort_lists()
        logger.py           The logging setup
        text.py             clean_line(): outside text, safe in a prompt, and
                            describe_age()
```


## The AI

How the planner, the agents and the models work together, with their
diagrams, is in [AI](../ai/README.md).


## Adding an Agent

1. Write its tools, if they do not exist (see below).
2. Add it to `AGENTS` in `core/ai/agents/registry.py`:

   ```python
   Agent(
       name="people",
       description="Finds the public profiles of a person. Its target is a name.",
       tools=(profiles, mentions),
       clean_target=clean_name,
   ),
   ```

3. Add `[agents.<name>]` with its model to `config/defaults/ai.toml`.

The planner reads its `description` to decide when to use it.


## Adding a Tool

1. Create a module in `core/tools/<topic>/` with an async function and
   `@tool`, as described in [Tools](../tools/README.md).
2. Add its settings class to `config/sections/tools.py`, and its section to
   `config/defaults/tools.toml`.
3. Add it to the `tools` of the agents that use it.
4. If it needs a real page, take a `Browser`: the search leaves the tool out
   where there is no Chromium or no screen.
5. If it runs a program, name it with `@tool(program="<name>")`, and install
   it in `setup/install.sh`, `setup/install.ps1` and
   `deploy/Dockerfile.evint`, as [subfinder](../tools/domains/subfinder.md#the-program)
   does.


## Related Pages

- [AI](../ai/README.md)
- [Agents](../ai/agents/README.md)
- [Tools](../tools/README.md)
- [Reports](../reports/README.md)
