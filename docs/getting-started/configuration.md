# Configuration

The configuration is in two folders, with the same three files:

```text
config/
    defaults/       The values of EvINT. Do not edit them.
        evint.toml
        ai.toml
        tools.toml
    user/           Yours, ignored by git. Optional: only what you change.
        evint.toml
        ai.toml
        tools.toml
```

EvINT works without `config/user/`. To change an option, create the file of
`config/user/` with the same name, and write only that option. Everything
else keeps the value of `config/defaults/`. For example, to give the
`domains` agent more turns:

```toml
# config/user/ai.toml
[agents.domains]
max_steps = 9
```

When a new version of EvINT adds options, they come with their defaults, so
your files keep working as they are.


## Files

| File | Holds |
| --- | --- |
| `evint.toml` | General options: the logs and the cache |
| `ai.toml` | Model providers, the planner and each agent |
| `tools.toml` | The network and each tool |
| `.env` (project root, copied from `.env.example`) | Secrets: API keys and passwords |

The values are read in this order, highest first:

1. Environment variables.
2. `.env`.
3. `config/user/`.
4. `config/defaults/`.

An environment variable starts with `EVINT_` and uses `__` between levels:

```bash
EVINT_LOG__LEVEL=DEBUG
```

```bash
EVINT_AGENTS__DOMAINS__MAX_STEPS=8
```

Settings go in the TOML files and secrets in `.env`, so that the TOML files
can be shared without leaking keys.


## Models

`ai.toml` has the model of the planner and of each agent. A model is named as
LiteLLM names it, `"<provider>/<model>"`:

```toml
[planner]
name = "ollama_chat/qwen2.5:3b"

[agents.domains]
name = "ollama_chat/qwen3.5:2b"
```

After changing a model of Ollama, pull it with `python main.py models pull`.

| Option | Meaning |
| --- | --- |
| `name` | `"<provider>/<model>"`, see the [LiteLLM providers](https://docs.litellm.ai/docs/providers) |
| `temperature` | 0 to 2. 0 keeps the answers stable |
| `seed` | The same seed and prompt give the same answer |
| `max_tokens` | Per answer. An answer cut by it is an error |
| `retries` | New tries after an invalid answer |
| `options` | Sent to the provider as they are, such as `num_ctx` and `think` for Ollama |

The planner has two more:

| Option | Meaning |
| --- | --- |
| `max_tasks` | Agents it may launch in one round |
| `max_rounds` | Rounds of tasks: after the first, only for what is missing |

And each agent three more:

| Option | Meaning |
| --- | --- |
| `max_steps` | Turns it may take, a repeated one too |
| `max_leads` | Names from the results of a step it may follow |
| `max_result_lines` | Results of a step the model sees; the rest are only counted |

`max_result_lines` decides how much of the context of the model the results
take. The values are never cut, so that a long one, such as an SPF record,
is read whole. Raising it needs a bigger `num_ctx`, or Ollama cuts the prompt
without saying so.

`options` is merged key by key, like the rest: to change one, write only that
one.

```toml
# config/user/ai.toml
[agents.domains]
options = { num_ctx = 16384 }
```

When you change the provider of a model, the part of `name` before the `/`,
its `temperature`, `seed` and `options` are not taken from
`config/defaults/`: the defaults are for Ollama, and another provider may not
know them, or refuse them. Write those that the new provider takes, if any:

```toml
# config/user/ai.toml
[agents.domains]
name = "anthropic/claude-opus-5-5"
```

An unset `temperature` or `seed` is not sent, and the provider uses its own.


## Providers

A provider section is named like the first part of the model name. Without
one, LiteLLM's defaults are used:

```toml
[providers.ollama_chat]
api_base = "http://localhost:11434"
timeout_seconds = 120.0
```

| Option | Meaning |
| --- | --- |
| `api_base` | The address of the server |
| `api_key` | Only in `.env`: `EVINT_PROVIDERS__<PROVIDER>__API_KEY` |
| `timeout_seconds` | Per request. Unset: LiteLLM's |


## Tools

`tools.toml` has the network and one section per tool:

```toml
[network]
user_agent = "EverythINT/0.1"

[tools.crtsh]
timeout_seconds = 60.0

[tools.subfinder]
max_seconds = 180.0

[tools.dns]
url = "https://cloudflare-dns.com/dns-query"
```

Every option is described in `config/defaults/tools.toml`, and the tools in
[Tools](../tools/README.md).


## Checking the Configuration

```bash
python main.py config check
```

```text
configuration is valid
```

`config show` prints the whole configuration in use as JSON, with the secrets
masked:

```bash
python main.py config show
```

A wrong value or an unknown key stops EvINT with the place and the reason:

```text
error: invalid configuration:
  unknown key "agents.domains.max_step" (allowed: max_leads, max_result_lines, max_steps, ...)
```


## Related Pages

- [Command Line](cli.md)
- [Agents](../ai/agents/README.md)
- [Troubleshooting](../troubleshooting/README.md)
