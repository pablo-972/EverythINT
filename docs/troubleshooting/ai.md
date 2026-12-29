# AI Problems

How to write the request, the models, the agents and their answers.


## The Request

### "Dime" is not "busca": the agent ends without looking anything up

The log shows `is done` before any `running`, and the report marks the answer
with `?`: it is what the model knows, and no tool checked it.

Small models read the verb of the request literally: with "dime la IP de
www.example.es" ("tell me"), a model of 2B answered from what it already knew
and ran no tool. Ask for a search instead:

| Instead of | Write |
| --- | --- |
| "dime la IP de www.example.es" | "busca la IP de www.example.es" |
| "tell me the IP of www.example.es" | "find the IP of www.example.es" |

```bash
python main.py search "busca la IP de www.example.es"
```

Bigger models search either way.


## Models

### `call to ollama_chat/... failed`

Ollama is not running, the model is not pulled, or `api_base` points
elsewhere. Check:

```bash
ollama list
```

### `model "..." not found, try pulling it first`

Ollama does not have a model of `ai.toml`. Pull them:

```bash
python main.py models pull
```

In Docker, `docker compose -f deploy/docker-compose.yml run --rm evint models
pull`.

### `cannot reach Ollama`

`models` could not connect to the `api_base` of `[providers.ollama_chat]`.
Check that Ollama is running. In Docker, start it first with
`docker compose -f deploy/docker-compose.yml up -d ollama`.

### `could not select device driver "nvidia"`

Docker cannot give the GPU to Ollama: the NVIDIA Container Toolkit is
missing. Install it, or remove `gpus: all` from `deploy/docker-compose.yml`
to run on the CPU.

### `litellm.Timeout ... Timeout passed=120.0`

The model took more than `timeout_seconds` for one answer. It happens on a
CPU, with long prompts, or while Ollama loads the model. Raise
`timeout_seconds` in `[providers.ollama_chat]` of `ai.toml`, or use a smaller
model.

### `answer from ... cut at 1024 tokens: raise its max_tokens`

The answer did not fit in `max_tokens`. Raise it for that model in
`ai.toml`. With models that think, check that `think = false` is in their
`options`, or the thinking can use all the tokens.

### `invalid answer from ...`

The model gave answers that did not follow the schema, even after `retries`
tries. Small models do it more. Use a bigger model for that agent, or raise
`retries`.


## Agents

### The agent repeats the same tool

Small models sometimes choose a tool they already ran. EvINT tells them and
lets them choose again, but each try counts for `max_steps`. A bigger model,
or a higher `max_steps`, helps.


## Results

### The answer says something the tools did not find

The answer is written by a model, and small models sometimes invent. The
facts are what the tools returned: in each step of the output, compare `found`
with `saw`. The JSON of the search, in `.evint/searches/`, has all of it.


## Related Pages

- [Troubleshooting](README.md)
- [AI](../ai/README.md)
- [Configuration](../getting-started/configuration.md#models)
