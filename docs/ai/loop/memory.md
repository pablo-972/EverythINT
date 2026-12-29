# Memory

An agent starts from what earlier searches found on its target. Two tables
hold it, in `.evint/db/evint.db`: the cache, with the facts, and the memory,
with what the models saw in them.


## Facts and Words

```mermaid
erDiagram
    cache ||--o{ memory : "seen in"
    cache {
        string tool PK
        string params PK
        string results
        datetime ran_at
    }
    memory {
        int id PK
        string tool FK
        string params FK
        string request
        string model
        string seen
        string leads
        datetime seen_at
    }
```

- **The cache** (`ToolCache`, `core/db/cache.py`) keeps every run of a tool
  that did not fail. The code writes it: they are facts.
- **The memory** (`Memory`, `core/db/memory.py`) keeps what the model saw in
  each result: its answer, its leads, which model and for which request.
  They are its words, never facts.

So each memory belongs to a result of the cache, and is deleted when that
result is replaced. A result has one memory each time a model looks at it.


## In a Run

```mermaid
flowchart LR
    Cache[(Cache)] --> Recall[Recall the target]
    Memory[(Memory)] --> Recall
    Recall --> Intro[First prompt of the agent]
    Intro --> Loop[The loop]
    Loop -->|results| Cache
    Loop -->|what the model saw| Memory
```

1. Before its first turn, the agent recalls the results that took its target
   as a parameter, still within `[cache] max_age_hours`, the newest first.
   Each comes with what a model saw in it the last time, and for which
   request.
2. They go in its first prompt, between `<memory>` and `</memory>`: the
   results as facts, and what was seen as words that may be wrong.
3. They count as steps already done: the model is told when it repeats one,
   and the target is not pending if a tool already looked at it.
4. Each new result is kept in the cache, and what the model saw in it, in the
   memory.

They are the first of the `findings` of its `AgentResult`, with the time they
ran in `remembered_at`, so the planner evaluates them and the report shows
them too.


## Limits

- `max_age_hours` (`[cache]` of `evint.toml`, 24 by default) is how long both
  last. With 0, both are off.
- There is no limit yet on how much of it the model sees.


## Related Pages

- [AI](../README.md)
- [The Loop of an Agent](README.md)
- [The Cache of the Tools](../../tools/README.md#the-cache)
