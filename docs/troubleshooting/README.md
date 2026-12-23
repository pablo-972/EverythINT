# Troubleshooting

Known issues and their fixes, grouped by where they happen.


## Categories

- [Configuration](#configuration)
- [Models](#models)
- [Tools](#tools)
- [Results](#results)


## Configuration

### `error: missing config/defaults/ai.toml: restore it with git`

A file of `config/defaults/` was deleted or renamed. It has the defaults of
every option, so EvINT cannot start without it. Get it back from git:

```bash
git checkout -- config/defaults/
```

### `invalid TOML file: .../config/user/ai.toml: ...`

One of your files is not valid TOML. The error says which file, and the line
and column of the mistake.

### `unknown key "..."`

A key in a TOML file or an `EVINT_*` variable is not an option. The error
lists the valid keys of that section. Check the spelling, such as `max_steps`
and not `max_step`.

### `error: ai.toml has no [agents.<name>]`

The agent has no model in `config/defaults/ai.toml` nor in yours. Every agent
of EvINT has its section in the defaults; an agent of your own needs it in
`config/user/ai.toml`.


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

### The agent repeats the same tool

Small models sometimes choose a tool they already ran. EvINT tells them and
lets them choose again, but each try counts for `max_steps`. A bigger model,
or a higher `max_steps`, helps.

### Small models: the agent ends without looking anything up

The log shows `is done` before any `running`, and the answer says that
nothing was found. Small models read the verb of the request literally: with
"dime la IP de www.example.es" ("tell me"), a model of 2B answered from what it
already knew and ran no tool. Ask for a search instead, with a verb such as
"busca" or "find":

```bash
python main.py search "busca la IP de www.example.es"
```

Bigger models search either way.


## Tools

### crt.sh answers `502`, `503` or nothing

crt.sh is often overloaded. The tool tries `tries` times, `wait_seconds`
apart, within `max_seconds`. If it still fails, try again later: the agent
goes on with DNS meanwhile.

### `subfinder is not installed`

The log says it when a search starts, and the agents go on without
subfinder. Run `bash setup/install.sh` (or `setup\install.ps1` on Windows),
which puts it in `.evint/bin/`, or install it by hand: see
[Installation](../getting-started/installation.md#subfinder). In Docker it is
in the image.

### `the registry of .es only answers whois to authorized addresses`

EvINT cannot find who registered a `.es` domain, unless Red.es authorizes your
address. See [whois](../tools/whois.md#rdap-and-whois) for how to ask for it,
or look the domain up by hand in [dominios.es](https://www.dominios.es).

### Few subdomains are looked up in DNS

An agent follows at most `max_leads` names per step. Raise it in
`[agents.<name>]` of `ai.toml`.


## Results

### The answer says something the tools did not find

The answer is written by a model, and small models sometimes invent. The
facts are what the tools returned: check them in the Agents part of the
output, or in the JSON with `-f json`.


## Related Pages

- [Configuration](../getting-started/configuration.md)
- [Command Line](../getting-started/cli.md)
