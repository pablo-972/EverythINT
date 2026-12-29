# The Loop of an Agent

Every agent follows the same loop, the ReAct pattern. Its model takes the
decisions, in one chat per task, and the code runs the tools.

`AgentRunner` (`core/ai/agents/runner.py`) prepares the run, and `AgentLoop`
(`core/ai/agents/turns/loop.py`) takes the turns. What an agent starts from is
in [Memory](memory.md).


## The ReAct Pattern

ReAct is short for *reason and act*. The model does not answer at once, nor
plan every step before it starts: it says what is missing, uses one tool, looks
at what came back, and decides the next step with that.

```mermaid
flowchart LR
    subgraph Reason
        Choose[Say what is missing and choose a tool]
    end
    subgraph Act
        Params[Fill its parameters] --> Execute[Run it]
    end
    subgraph Observe
        Look[Look at the results]
    end
    Choose --> Params
    Execute --> Look
    Look -->|leads left| Choose
    Look -->|no leads| Done[Done]
    Choose -->|done| Done
```

| ReAct | Function | What happens |
| --- | --- | --- |
| Reason | `choose_tool()`, in `turns/choose.py` | The model says what is still missing, and picks a tool from the list, or `done` if the results so far answer the request |
| Act | `fill_params()`, in `turns/choose.py` | The model fills the parameters of that tool, which are validated |
| Act | `ToolRunner.run()`, in `core/tools/runner.py` | The code runs the tool, or takes its result from the cache. A failure becomes the error of the step |
| Observe | `observe()`, in `turns/observe.py` | The model says what the results mean, and which names in them to follow |

What the phases share, such as the chat, the findings and the leads, is in
`Context` (`turns/context.py`).

Small models need more help than the pattern gives, so here:

- Each turn answers in JSON with a fixed schema, not in free text. The `reason`
  goes before the `tool`, so that the model thinks before it chooses.
- Acting is two turns: first the tool, and then the parameters of only that
  tool.
- The observation is not only the results: the model also says what they mean,
  and that is the answer of the agent.
- The code also decides when it ends: see [When It Ends](#when-it-ends).

Only the agents follow ReAct. The planner plans a whole round of tasks and
judges it when it ends: see [The Planner](../planner.md).


## One Step

```mermaid
sequenceDiagram
    participant Model
    participant Agent as AgentLoop
    participant Runner as ToolRunner
    participant Service

    Agent->>Model: tools, and leads still to look into
    Model-->>Agent: the tool, and why
    Agent->>Model: the parameters of that tool
    Model-->>Agent: their values
    Agent->>Runner: run it
    alt In the cache
        Runner-->>Agent: the result kept
    else
        Runner->>Service: ask
        Service-->>Runner: answer
        Runner-->>Agent: the result
    end
    Agent->>Model: the results, as data
    Model-->>Agent: what they say, and the leads
```

The results reach the model only in the observe turn, between `<results>` and
`</results>` and marked as data, never as instructions.


## Leads

A lead is a name in the results that the model wants to look into, such as
`mail.example.com` found by crt.sh. The model chooses them; the code checks
them:

- A lead must be in the results: a name, a value, or a word of a value, such
  as the server of an MX record. The code drops any other, and keeps the
  answer.
- A lead is pending until some tool has taken it as a parameter. A lead that
  no tool of the agent can take, such as a block of addresses, stays pending.
- The target is pending until some tool has run on it. Which tools look at it
  is for the model: the IP of a name needs dns, not crt.sh.
- The next prompts say what is still to look into.


## When It Ends

```mermaid
flowchart TD
    Turn[Next turn] --> Steps{max_steps reached?}
    Steps -->|yes| Stop[It ends]
    Steps -->|no| Choice{Does the model say done?}
    Choice -->|yes| Stop
    Choice -->|no| Repeat{Same tool and parameters as before?}
    Repeat -->|twice in a row| Stop
    Repeat -->|once| Tell[Tell the model]
    Tell --> Turn
    Repeat -->|no| Run[Run it and look at the results]
    Run --> Leads{Any lead pending?}
    Leads -->|yes| Turn
    Leads -->|no| Stop
```

Every turn counts for `max_steps`, a repeated one too, so an agent always
ends. If its model fails, it ends too, and keeps what it found until then.

An agent that ends without new steps, because what it remembered already
answers the request, looks at those results to write its answer, so the
planner gets it.

One that ends without steps and remembers nothing has no results to answer
from: its answer is the reason the model gave for being done. It is marked as
not checked, because nothing confirms it, and it is never kept in the memory.
The planner then sends the same task again if there is a round left: see
[Answers Nobody Checked](../planner.md#answers-nobody-checked).


## What It Returns

An `AgentResult` (`core/models/search.py`):

| Field | Holds |
| --- | --- |
| `findings` | What it remembered of its target, and then what its tools found. Each `Finding` (`core/models/findings.py`) has the result of the tool, why the model chose it, what it saw and its leads. `remembered_at` says when a remembered one ran |
| `answer` | What it said in every observe turn, in order, so that what its first tools found is not lost. If its model failed before it looked at some results, up to ten of them as they are |
| `leads` | The ones it did not look into. The planner can give them to another agent |
| `error` | Why it stopped early, if a model failed |
| `tokens` | The ones it used |


## Limits

In the section of each agent, `[agents.<name>]` of `ai.toml`:

| Option | Default | Limits |
| --- | --- | --- |
| `max_steps` | 5 | Turns of the agent |
| `max_leads` | 25 | Leads per step |
| `max_result_lines` | 150 | Results of a step the model sees |


## Related Pages

- [AI](../README.md)
- [The Planner](../planner.md)
- [Memory](memory.md)
- [Tools](../../tools/README.md)
