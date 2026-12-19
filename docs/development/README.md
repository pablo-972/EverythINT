# Development

How the code is organized and checked. The layout of each package is in
[Architecture](../architecture/README.md).


## Checks

The checks run with the virtual environment active, and leave no cache in
the project: ruff runs with `--no-cache`, mypy
has its cache turned off in `pyproject.toml`, and the bytecode goes to a
temporary folder:

```bash
export PYTHONPYCACHEPREFIX="${TMPDIR:-/tmp}/pycache"
```

```bash
ruff check --no-cache .
```

```bash
ruff format --no-cache --check .
```

```bash
mypy
```

mypy runs in strict mode with the Pydantic plugin, and ruff with a line length
of 80.


## Conventions

- **The core is independent of the interfaces.** `core/` never imports
  `cli/`, never prints and never exits. It returns models and raises project
  exceptions, so a web interface can reuse it.
- **Pydantic at every boundary**: the settings, the parameters of the tools,
  their results, the answers of the models and the reports. Internal data may
  be a frozen dataclass.
- **Nothing tunable in the code.** Every value a user may change is an option,
  with its default in `config/defaults/`. The settings classes only define
  types and limits.
- **Models choose; the code runs.** What a model may choose is an `enum` or is
  checked against the results, and what it writes is validated.
- **Fetched content is data.** It goes into prompts delimited and marked as
  data, and every value of a service is a `Text` in the terminal, a protected
  cell in the CSV, and so on.
- **Plain code.** Loops and `if` blocks before nested comprehensions or
  clever idioms. Short, direct comments, only when the code cannot say it.


## Testing Without Models

The models are slow, so the logic is checked without them: `ask()` can be
replaced by a function that returns written answers, and the client inside
`Network` by an `httpx2.MockTransport` that answers as each service would.


## Documentation

Each folder of `docs/` is a section with its `README.md`, linked from the
README of the project. The logo is in `docs/media/`, in a light and a dark
version.


## Related Pages

- [Architecture](../architecture/README.md)
- [Roadmap](../roadmap/README.md)
