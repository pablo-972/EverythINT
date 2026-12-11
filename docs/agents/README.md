# Agents

A search has one planner and any number of agents. The planner decides what
to look for; each agent decides how, with its own tools. Each one has its own
model, set in `ai.toml`.


## The Planner

The planner keeps one chat for the whole search, so that it
remembers what it planned and what it found.

```mermaid
flowchart LR
    Plan[Plan] --> Tasks[Run the tasks]
    Tasks --> Evaluate[Evaluate]
    Evaluate -->|achieved or last round| Answer[Answer]
    Evaluate -->|missing| Replan[Plan what is missing]
    Replan --> Tasks
```

| Turn | It gets | It answers |
| --- | --- | --- |
| Plan | The request and the list of agents | Tasks: agent, target and objective |
| Evaluate | What each task ran, found and answered | The answer, whether it is achieved, and what is missing |
| Plan again | What is missing | New tasks for only that |

The code checks every plan:

- The agent of a task is one of the agents that exist.
- Its target is valid for that agent, such as a domain for `domains`.

An invalid plan is sent back to the model with the error. Two tasks of one
agent on one target would repeat the same searches, so the code joins them in
one, with both objectives. `max_tasks` limits the tasks of a round, and
`max_rounds` the rounds.


## The Loop of an Agent

Every agent follows the same loop. Its model takes the decisions, in one
chat per task, and the code runs the tools.

```mermaid
flowchart LR
    Choose[Choose a tool] --> Params[Fill its parameters]
    Params --> Execute[Run it]
    Execute --> Observe[Look at the results]
    Observe -->|leads left| Choose
    Observe -->|no leads| Done[Done]
```

| Phase | Module | What happens |
| --- | --- | --- |
| Choose | `turns/tool.py` | The model picks a tool from the list, and says why |
| Params | `turns/tool.py` | The model fills the parameters of that tool, which are validated |
| Execute | `loop.py` | The code runs the tool. A failure becomes the error of the step |
| Observe | `turns/observe.py` | The model says what the results mean, and which names in them to follow |

The results reach the model only in the observe turn, between `<results>`
and `</results>` and marked as data, never as instructions.


## Leads

A lead is a name in the results that the model wants to look into, such as
`mail.example.com` found by crt.sh. The model chooses them; the code checks
them and decides when the agent stops:

- A lead must be in the results: a name, a value, or a word of a value, such
  as the server of an MX record. The model cannot invent one.
- The agent goes on while some lead has not been used as a parameter yet.
- The target stays pending until every tool of the agent has run on it.
- The next prompts say what is still to look into, and which tools have not
  looked at the target: `example.com (not yet with crtsh)`.

When the model repeats a step, with the same tool and parameters, it is told
so and chooses again. Every turn counts for `max_steps`, a repeated one too,
so an agent always ends.


## What an Agent Returns

An `AgentResult` has every step, with the reason of the model, the result of
the tool, what the model saw and its leads; the last answer; the leads it did
not look into; the error, if a model failed; and the tokens it used. The
planner evaluates it, and the report shows it.


## Limits

All of them are options of each agent in `ai.toml`:

| Option | Default | Limits |
| --- | --- | --- |
| `max_steps` | 5 | Turns of the agent |
| `max_leads` | 10 | Leads per step |
| `max_result_lines` | 150 | Results of a step the model sees |
| `max_value_length` | 150 | Characters of each result the model sees |


## Agents

| Agent | Target | Tools |
| --- | --- | --- |
| [domains](domains.md) | A domain | crt.sh, DNS |


## Related Pages

- [Tools](../tools/README.md)
- [Configuration](../getting-started/configuration.md#models)
- [Architecture](../architecture/README.md)
