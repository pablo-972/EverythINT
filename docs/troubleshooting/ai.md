# AI Problems

How to write the request, the models, the agents and their answers.


## Prompt Engineering

This is above all for small models, such as the default one, of 2B: they read
the request literally, so a word can change the whole search. Bigger models
depend less on it.

Two habits help: ask for a search, and say what you want so that it cannot be
read in another way.

### "Dime" is not "busca": the agent searches too little

An agent always runs some tool, or remembers its results, before it ends. But a
small model may still stop too soon: the log shows `is done` with something
`missing`.

Small models read the verb of the request literally: with "dime la IP de
www.example.es" ("tell me"), a model of 2B answered from what it already knew
when it could still end without a tool. Ask for a search instead:

| Instead of | Write |
| --- | --- |
| "dime la IP de www.example.es" | "busca la IP de www.example.es" |
| "tell me the IP of www.example.es" | "find the IP of www.example.es" |

```bash
python main.py search "busca la IP de www.example.es"
```

Bigger models search either way.

### "Of" is not "related to": the agents look for a file that does not exist

With "any pdf of github.com", a model of 2B looked for one file named
`github.com.pdf`. The first search already found PDF files of that site, but
they did not count as the answer: the planner asked for more, and other agents
ran tools that cannot find files, such as `whois`. With "related to", nearly the
same search was enough:

| Instead of | Write | What it did |
| --- | --- | --- |
| "any pdf of github.com" | "any pdf related to github.com" | 7 tools in 2 rounds, not achieved, against 1 tool, achieved |

```bash
python main.py search "any pdf related to github.com"
```

The sign is in the log: `missing` names something you did not ask for, such as
`github.com.pdf`. Look at `found` in the first step, since the answer may be
there, and write the request in another way.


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
