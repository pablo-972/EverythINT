# Talking to a Model

Every call to a model goes through `Chat.ask()` (`core/ai/chat.py`), which
uses LiteLLM: the same code works with Ollama and with a hosted provider.


## One Question

```mermaid
flowchart TD
    Ask[Prompt and JSON schema] --> Send[Send the chat]
    Send --> Cut{Cut by max_tokens?}
    Cut -->|yes| Error[ModelError]
    Cut -->|no| Valid{Does it follow the schema?}
    Valid -->|yes| Keep[Keep it in the chat]
    Valid -->|no| Tries{Retries left?}
    Tries -->|yes| Again[Send back the errors]
    Again --> Send
    Tries -->|no| Error
```

1. The answer is a Pydantic class. Its JSON schema goes to the model as the
   response format, so Ollama can only generate valid JSON of that shape.
2. The answer is validated. If it is not valid, the errors are sent back and
   the model tries again, up to `retries` times. The chat never keeps an
   invalid answer.
3. An answer cut by `max_tokens` is an error at once: another try would be
   cut at the same point.

What a model may choose is limited in the schema itself: the name of a tool
or an agent is an `enum` built for that turn. The targets and the leads are
checked when the answer is validated.


## One Chat per Role

```mermaid
flowchart LR
    Planner[Planner] --> A[Its chat, for the whole search]
    First[Agent on example.com] --> B[Its chat, for that task]
    Second[Agent on 1.1.1.1] --> C[Its chat, for that task]
```

Every prompt only adds what is new, and Ollama reuses the part it already
read. An agent never sees the chat of the planner, nor the one of another
agent.


## When a Model Fails

| Who | What happens |
| --- | --- |
| The planner, in its first plan | The search stops, and the error is printed |
| The planner, later | The search ends as not achieved, with what the agents found until then. The error is in the log |
| An agent | It stops, and keeps what it found. The planner sees why, and goes on |


## Which Model

The planner and each agent have their own section in `ai.toml`, so they can
use different models. The planner makes few calls, so it may use a bigger
one. See [Configuration](../getting-started/configuration.md#models).


## Related Pages

- [AI](README.md)
- [Configuration](../getting-started/configuration.md#models)
- [AI Problems](../troubleshooting/ai.md)
