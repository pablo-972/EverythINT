# AI

How the models work in EvINT: who decides what, in which order, and how the
code keeps them in line. Everything here is in `core/ai/`.

One planner reads the request and gives tasks to the agents. Each agent
searches with its own tools. The models only choose and fill in: the code
runs every tool and checks every answer.


## The Pieces

```mermaid
flowchart TD
    Request[Request] --> Planner[Planner]
    Planner -->|tasks| Runner[AgentRunner]
    Runner --> Loop[AgentLoop]
    Loop -->|tool and parameters| Tools[ToolRunner]
    Tools -->|results| Loop
    Memory[(Memory)] -->|earlier searches| Runner
    Loop -->|what the model saw| Memory
    Runner -->|answer and leads| Planner
    Planner --> Result[SearchResult]

    Planner --> Chat[Chat]
    Loop --> Chat
    Chat --> Models[(Models)]
```

| Piece | Module | What it does |
| --- | --- | --- |
| Planner | `planner.py`, `planning/` | Plans the tasks, evaluates what was found, and plans again what is missing |
| AgentRunner | `agents/runner.py` | Prepares an agent for a task: its target, its memory and its chat |
| AgentLoop | `agents/turns/` | The turns of one agent, with the ReAct pattern: choose a tool, run it, look at the results |
| Chat | `chat.py` | The only code that talks to a model |
| Registry | `agents/registry.py` | Every agent the planner may launch |
| Ollama | `ollama_models.py` | Pulls and removes the models of Ollama |


## A Search, Step by Step

```mermaid
sequenceDiagram
    actor User
    participant Planner
    participant Agent
    participant Tool

    User->>Planner: request
    Planner->>Planner: plan the tasks
    loop Each round, up to max_rounds
        loop Each task, one after another
            Planner->>Agent: request and target
            loop Each step, up to max_steps
                Agent->>Tool: parameters
                Tool-->>Agent: results
                Agent->>Agent: look at them, choose leads
            end
            Agent-->>Planner: answer and leads left
        end
        Planner->>Planner: judge the answers, plan what is missing
    end
    Planner-->>User: the answers of the agents
```


## Who Decides What

| Decision | Who | How it is limited |
| --- | --- | --- |
| Which agents run | The planner's model | An `enum` with the agents that exist, at most `max_tasks` |
| The target of a task | The planner's model | Checked by the agent: a domain for `domains`, a public IP address for `ips`, any text for `dorks` |
| Which tool runs | The agent's model | An `enum` with the tools of that agent, or `done` |
| The parameters | The agent's model | Validated by the types of the tool |
| Which leads to follow | The agent's model | Only names in the results, at most `max_leads` |
| The answer | The agents' models | The planner judges it, and does not write it again |
| Running a tool | The code | A model never gets a shell |
| When to stop | Both | The model says which parts of the request are answered; the code does not let it end without results, and limits the rounds, the steps and the repeats |


## What Comes From Outside

The results of the tools are written by others, such as the TXT records of a
domain, and may try to give orders to the model. So they go in the prompt
between tags and marked as data, never as instructions, and the code cleans
each text first (`clean_line()`): one line, without `<` or `>`, so that it
cannot close its block.


## Pages

- [The Planner](planner.md)
- [The Loop of an Agent](loop/README.md): the ReAct pattern, step by step
- [Memory](loop/memory.md): what an agent starts from
- [Talking to a Model](models.md)
- [Agents](agents/README.md): each one, its target and its tools


## Related Pages

- [Tools](../tools/README.md)
- [Architecture](../architecture/README.md)
