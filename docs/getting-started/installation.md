# Installation

EvINT needs its Python dependencies and, with the default configuration, a
local model in Ollama. It runs on this machine or in Docker.


## Setup Scripts

`setup/` installs everything in one step: it creates `.venv`, installs
`requirements.txt`, downloads subfinder and Chromium, installs and starts Ollama, pulls the
models of `ai.toml`, and removes what it downloaded. It skips what is already done, so it can run again after a
change. On Linux:

```bash
bash setup/install.sh
```

On Windows, in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File setup\install.ps1
```

It needs Python 3.12 or later. Ollama comes from its official installer: on
Linux it asks for `sudo`. The sections below do the same by hand.


## Dependencies

Create a virtual environment, activate it, and install the dependencies:

```bash
python3 -m venv .venv
```

```bash
source .venv/bin/activate
```

```bash
pip install -r requirements.txt
```

Every command of these pages runs with it active, as `python main.py`.

The development tools, ruff and mypy, are in `requirements-dev.txt`, which
also installs everything of `requirements.txt`:

```bash
pip install -r requirements-dev.txt
```


## subfinder

The `domains` agent also finds subdomains with
[subfinder](https://github.com/projectdiscovery/subfinder), a program of its
own. The setup scripts download its release, check it against the checksums
of the release and put it in `.evint/bin/`: Go is not needed. By hand,
download `subfinder_<version>_<system>_<arch>.zip` of the version in
`setup/install.sh`, and put the `subfinder` inside it (`subfinder.exe` on
Windows) in `.evint/bin/`. EvINT also finds it in the `PATH`.

The files subfinder writes go in `.evint/tools/subfinder/`, not in your
home folder.


## Chromium

The `dorks` agent searches in a window of Chromium. The setup scripts put it in
`.evint/browsers/`, about 430 MB, apart from any browser you have. By hand, on
Linux:

```bash
PLAYWRIGHT_BROWSERS_PATH="$PWD/.evint/browsers" python -m playwright install --no-shell chromium
```

On Windows, in PowerShell:

```powershell
$env:PLAYWRIGHT_BROWSERS_PATH = "$PWD\.evint\browsers"
python -m playwright install --no-shell chromium
```

It needs a screen. In WSL, Windows 11 shows its window. In Docker there is
none, so the agent is left out.


## Models

By default the planner and the agents use `qwen3.5:2b`, through a local
[Ollama](https://ollama.com). Install Ollama, then pull the models of
`ai.toml`, yours included:

```bash
python main.py models pull
```

Run it again after changing a model. The old one stays in Ollama until you
remove it:

```bash
python main.py models rm qwen2.5:3b
```

It is small enough for a CPU, where they work, slowly. With a GPU, or
with more memory, bigger models answer better: change them in `ai.toml`, see
[Configuration](configuration.md#models).

Any provider that [LiteLLM](https://docs.litellm.ai/docs/providers) supports
works too, hosted ones included. Their API keys go in `.env`.


## Docker

`deploy/` has two images, each with its Dockerfile, and a
`docker-compose.yml` that joins them:

| Image | Dockerfile | Holds |
| --- | --- | --- |
| `evint` | `Dockerfile.evint` | EvINT: the core, the tools, subfinder and the command line |
| `ollama` | `Dockerfile.ollama` | Ollama, with the GPU |

Ollama uses an NVIDIA GPU, which needs the
[NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html).
Without a GPU, remove `gpus: all` from `docker-compose.yml`: it works on the
CPU, slowly.

The image of EvINT installs `requirements.txt` with pip. From the project
folder, start Ollama:

```bash
docker compose -f deploy/docker-compose.yml up -d ollama
```

Pull the models of `ai.toml`, once and after changing one:

```bash
docker compose -f deploy/docker-compose.yml run --rm evint models pull
```

Each command of EvINT is a container that ends with it:

```bash
docker compose -f deploy/docker-compose.yml run --rm evint search "busca la IP de www.example.com"
```

The container reads your changes from `config/user/` and `.env`, reaches
Ollama at `http://ollama:11434`, and keeps its logs, its cache and the full
report of every search in a volume. With `-f` it saves the report in
`reports/` of the project. Ollama keeps its models in another volume.


## Related Pages

- [Configuration](configuration.md)
- [Troubleshooting](../troubleshooting/README.md)
