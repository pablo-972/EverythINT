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
| Plan | The request and the list of agents | Tasks: agent and target |
| Evaluate | What each task recalled, ran, found and answered | The answer, whether it is achieved, and what is missing |
| Plan again | What is missing, and the tasks already done | New tasks for only that |

The code checks every plan:

- The agent of a task is one of the agents that exist.
- Its target is valid for that agent, such as a domain for `domains`.

An invalid plan is sent back to the model with the error. Two tasks of one
agent on one target would repeat the same searches, so the code keeps one.

The model writes no objective for a task: every agent gets the request of
the user as it is, so a small model cannot narrow it or widen it. From the
second round the code adds what the last evaluation found missing, in a
"Still missing" line of the agent's intro. `max_tasks` limits the tasks of a round, and
`max_rounds` the rounds.

A task may repeat the agent and target of an earlier round: that agent starts
from what the first one found (see [What It Remembers](#what-it-remembers)),
so it only spends turns of its model on what is new.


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
    Choose -->|done| Done
```

| Phase | Module | What happens |
| --- | --- | --- |
| Choose | `turns/choose.py` | The model picks a tool from the list, or `done` if the results so far answer the request, and says why |
| Params | `turns/choose.py` | The model fills the parameters of that tool, which are validated |
| Execute | `tools/runner.py` | The code runs the tool, or takes its result from the cache. A failure becomes the error of the step |
| Observe | `turns/observe.py` | The model says what the results mean, and which names in them to follow |

The results reach the model only in the observe turn, between `<results>`
and `</results>` and marked as data, never as instructions.

The answer of the agent is what it said in every observe turn, in order, so
that the planner also sees what its first tools found.


## What It Remembers

Before its first turn, the agent recalls what earlier searches found on its
target: the results of the cache that took the target as a parameter, still
within `[cache] max_age_hours`, each with what a model saw in it the last
time and for which request. They go in its first prompt, between `<memory>`
and `</memory>`: the results as facts, what was seen as words of a model
that may be wrong.

They also count as steps already done, so the model is told when it repeats
one, and the target is not pending if a tool already looked at it. They are
not steps of this agent: its `AgentResult` has them apart, in `recalled`, so
that the planner evaluates them too.

There is no limit yet on how much of it the model sees: see the
[roadmap](../roadmap/README.md).


## Leads

A lead is a name in the results that the model wants to look into, such as
`mail.example.com` found by crt.sh. The model chooses them; the code checks
them and decides when the agent stops:

- A lead must be in the results: a name, a value, or a word of a value, such
  as the server of an MX record. The model cannot invent one.
- The agent goes on while some lead has not been used as a parameter yet.
- The target stays pending until some tool has run on it. Which tools look
  at it is for the model: the IP of a name needs dns, not crt.sh.
- The next prompts say what is still to look into.

When the model repeats a step, with the same tool and parameters, it is told
so and chooses again; the second repeat in a row stops the agent. Every turn
counts for `max_steps`, a repeated one too, so an agent always ends.

An agent that ends without new steps, because what it remembered already
answers the request, looks at those results to write its answer, so the
planner gets it.


## What an Agent Returns

An `AgentResult` has what it recalled; every step, with the reason of the
model, the result of the tool, what the model saw and its leads; the last
answer; the leads it did not look into; the error, if a model failed; and
the tokens it used. The planner evaluates it, and the report shows it,
except what it recalled, which the report does not show yet.


## Limits

All of them are options of each agent in `ai.toml`:

| Option | Default | Limits |
| --- | --- | --- |
| `max_steps` | 5 | Turns of the agent |
| `max_leads` | 25 | Leads per step |
| `max_result_lines` | 150 | Results of a step the model sees |


## Agents

| Agent | Target | Tools |
| --- | --- | --- |
| [domains](domains.md) | A domain or one of its names | crt.sh, subfinder, DNS, whois |


## Related Pages

- [Tools](../tools/README.md)
- [Configuration](../getting-started/configuration.md#models)
- [Architecture](../architecture/README.md)
