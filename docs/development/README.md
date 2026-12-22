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

```bash
pytest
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


## Tests

The tests are unit tests: no models, no network, and a database in a
temporary folder. They have the folders of the code, as in a Java project:
`core/db/cache.py` is tested in `tests/core/db/test_cache.py`, with a class
for each class or function.

Each test checks one thing, says it in its name, and has three parts:

```python
def test_joins_the_lines(self) -> None:
    # Arrange
    text = " first\n second "

    # Act
    result = clean_line(text)

    # Assert
    assert result == "first second"
```

`Arrange` is left out when there is nothing to prepare. What several tests
share is apart:

- `tests/conftest.py`: the fixtures. `model` answers instead of LiteLLM,
  `make_network` gives a `Network` whose requests a function answers, and
  `sessions` is an empty database.
- `tests/support/`: `builders.py` makes valid objects, so that a test only
  gives what it is about, and `fakes.py` has the models and their answers.


## Documentation

Each folder of `docs/` is a section with its `README.md`, linked from the
README of the project. The logo is in `docs/media/`, in a light and a dark
version.


## Related Pages

- [Architecture](../architecture/README.md)
- [Roadmap](../roadmap/README.md)
