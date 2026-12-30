# The Planner

The planner gives out the targets and judges the answers; each agent decides how
to search, and answers. The planner keeps one chat for the whole search, so that
it remembers what it planned and what the agents found.

Its code is in `core/ai/planner.py`, and its turns in `core/ai/planning/`.


## Its Turns

```mermaid
flowchart LR
    Plan[Plan] --> Tasks[Run the tasks]
    Tasks --> Evaluate[Evaluate]
    Evaluate -->|achieved or last round| Answer[Answer]
    Evaluate -->|missing| Replan[Plan what is missing]
    Replan --> Tasks
```

| Turn | Module | It gets | It answers |
| --- | --- | --- | --- |
| Plan | `plan.py` | The request and the list of agents | Tasks: agent and target |
| Evaluate | `evaluate.py` | What each task recalled, ran, found and answered | What is missing, and whether the request is achieved |
| Plan again | `plan.py` | What is missing, and the tasks already done | New tasks for only that |

The tasks of a round run one after another.


## A Task

| Field | Who writes it | Meaning |
| --- | --- | --- |
| `agent` | The model | Who does it |
| `target` | The model | What it investigates, copied from the request or the results |
| `others` | The code | The targets of the other tasks of its round |
| `missing` | The code | From round 2, what the last evaluation found missing |

The agent sees the request as the user wrote it: a small model that writes it
again for each agent loses parts of it. If it also asks about other targets, the
first prompt of the agent says which is its own, and that other agents
investigate `others`. `missing` goes in a "Still missing" line.


## How a Plan Is Checked

```mermaid
flowchart TD
    Answer[Plan of the model] --> Agent{Does the agent exist?}
    Agent -->|yes| Target{Can it take the target?}
    Target -->|yes| Join[Join repeated tasks]
    Join --> Run[Run the tasks]
    Agent -->|no| Retry[Send it back with the error]
    Target -->|no| Retry
    Retry --> Answer
```

- The agent of a task is one of the agents that exist.
- Its target is valid for that agent: a domain for `domains`, a public IP
  address for `ips`, any text for `dorks`. The code also cleans it: `Example.COM` becomes
  `example.com`.
- There is at least one task, and at most `max_tasks`.

Two tasks of one agent on one target would repeat the same searches, so the
code keeps the first.

The descriptions of the agents have no examples of targets: small models plan
tasks on them, as if the request asked for them.


## The Evaluation

For each task of the round, the model sees which tools ran and with what, how
many results each one gave, the errors, the answer of the agent and the leads
it did not look into. It does not see the results one by one: what it knows of
them is what the agent answered.

It judges against the request of the user, which is given again, and not
against what the last round was missing. If it says that the request is
achieved, the code leaves `missing` empty, whatever the model wrote there.

It only judges. The answer of the search is what the agents answered, with a
line per target when there are several (`SearchResult.answer`): the planner does
not see the results, so if it wrote the answer again it could spoil it. If a
model failed before it looked at some results, the answer has them as they are.


## Answers Nobody Checked

An agent may answer with what its model knows, without running any tool or
remembering any result. The planner sees it as `answer (not checked, from what
the model knows)`, and small models often make such answers up. So the code does
not take it as good while there is a round left, whatever the evaluation says:
the same agent gets the same task again, and is told that the result of a tool
that confirms it is missing. That round is only for those tasks.

If there is no round left, the answer is kept and the report says that it is not
checked.


## From One Agent to Another

A new round can go to another agent, with a name that the first one found:

```mermaid
sequenceDiagram
    participant Planner
    participant domains
    participant ips

    Planner->>domains: www.example.com, its IP address
    domains-->>Planner: it is 1.1.1.1
    Planner->>Planner: missing, who holds that address
    Planner->>ips: 1.1.1.1, who holds it
    ips-->>Planner: the holder
    Planner->>Planner: achieved
```

A task may also repeat the agent and target of an earlier round. That agent
starts from what the first one found (see [Memory](loop/memory.md)), so it only
spends turns of its model on what is new.


## Limits

In `[planner]` of `ai.toml`:

| Option | Default | Limits |
| --- | --- | --- |
| `max_tasks` | 5 | Tasks of a round |
| `max_rounds` | 2 | Rounds |


## Related Pages

- [AI](README.md)
- [The Loop of an Agent](loop/README.md)
- [Agents](agents/README.md)
