# Command Line

```text
python main.py [--log-level LEVEL] <command> ...
```

`--log-level` (`DEBUG`, `INFO`, `WARNING` or `ERROR`) changes the logs of one
run. It goes before the command, and overrides `log.level` of `evint.toml`.


## search

Plans a request, runs the agents, and shows what they found:

```bash
python main.py search "all the IP addresses of the subdomains of example.com"
```

| Option | Meaning |
| --- | --- |
| `request` | What to find, in your own words and in any language |
| `-f`, `--format` | Also save the result: `json`, `csv` or `stix` |
| `-o`, `--output` | Folder of the saved result. Default: `reports/` |

With a small model, ask for a search: "busca" or "find", not "dime" or "tell
me". See [Prompt Engineering](../troubleshooting/ai.md#prompt-engineering).

The result is always shown in the terminal, in four parts:

| Part | What it shows |
| --- | --- |
| Prompt | Your request |
| Answer | The answer of the planner, `✓` when it is achieved, and what is missing |
| Planner | The tasks of each round, and its evaluation of the round |
| Agents | For each agent, each step: the tool, why, what it found, what the model saw and its leads |

Long results are cut on the screen. The full report, with all that the tools
returned, is always saved as JSON in `.evint/searches/`, named by its time in
UTC. With `-f`, the result is also saved in `reports/`, in that format:

```text
saved: reports/search-20261206-215835.csv
full report: .evint/searches/search-20261206-215835.json
```

The formats are described in [Reports](../reports/README.md).

A search takes from seconds to minutes: each answer of a model takes time,
and some services, such as crt.sh, are slow.


## config

```bash
python main.py config check
```

Validates the configuration: `config/defaults/` with your changes of
`config/user/` and the environment.

```bash
python main.py config show
```

Prints the configuration in use as JSON, with the secrets masked.


## models

```bash
python main.py models pull
```

Pulls into Ollama the models of `ai.toml` that it does not have yet: those of
the planner and of every agent, with a progress bar. Models of other
providers are skipped.

```bash
python main.py models rm qwen2.5:3b
```

Removes models from Ollama, or those of `ai.toml` without any. `remove` is
the same.


## Logs

Every run writes its logs to the terminal and to `.evint/logs/evint.log`. At
`INFO` they show each decision of the planner and the agents (here without
the time and the module):

```text
plan: domains on example.com
domains on example.com: all the IP addresses of the subdomains
domains chooses crtsh: The subdomains are needed first.
running crtsh {"domain": "example.com"}
domains sees: The tool found 42 subdomains, including www and mail.
domains follows: www.example.com, mail.example.com
evaluation (achieved: True): ...
```


## Errors

Errors of the configuration, the models or the request are printed as one
line, and EvINT exits:

```text
error: ai.toml has no [agents.domains]
```

A tool that fails does not stop the search: its error is shown in its step,
and the agent goes on. See [Troubleshooting](../troubleshooting/README.md).
