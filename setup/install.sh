#!/usr/bin/env bash
# Installs EvINT on Linux: the Python environment, Ollama and the models of
# ai.toml. Safe to run again: it skips what is already done.
set -euo pipefail

ROOT_PATH="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV_PATH="$ROOT_PATH/.venv"
VENV_PYTHON="$VENV_PATH/bin/python"
WORK_PATH="$ROOT_PATH/.evint"
DOWNLOAD_PATH="$WORK_PATH/downloads"
OLLAMA_LOG_PATH="$WORK_PATH/logs/ollama.log"

PYTHON_VERSION="3.12"
OLLAMA_INSTALLER_URL="https://ollama.com/install.sh"
OLLAMA_URL="http://localhost:11434"
# Seconds to wait for Ollama after starting it.
OLLAMA_WAIT=30


main() {
    cd "$ROOT_PATH"

    test_python
    create_venv
    install_requirements
    install_ollama
    start_ollama
    install_models

    echo "done: activate it with 'source .venv/bin/activate'"
}


test_python() {
    if ! command -v python3 >/dev/null; then
        fail "python3 not found: install Python $PYTHON_VERSION or later"
    fi

    if ! python3 -c "import sys; sys.exit(sys.version_info < (3, 12))"; then
        fail "python3 is older than $PYTHON_VERSION"
    fi
}

create_venv() {
    if [[ -x "$VENV_PYTHON" ]]; then
        echo "virtual environment: already in .venv"
        return
    fi

    echo "virtual environment: creating .venv"
    python3 -m venv "$VENV_PATH"
}

install_requirements() {
    echo "dependencies: installing requirements.txt"
    "$VENV_PYTHON" -m pip install --quiet --upgrade pip
    "$VENV_PYTHON" -m pip install --quiet -r requirements.txt
}

install_ollama() {
    if command -v ollama >/dev/null; then
        echo "ollama: already installed"
        return
    fi

    echo "ollama: installing it, with the official script (asks for sudo)"
    mkdir -p "$DOWNLOAD_PATH"
    local installer="$DOWNLOAD_PATH/ollama-install.sh"
    download "$OLLAMA_INSTALLER_URL" "$installer"
    sh "$installer"
}

start_ollama() {
    if is_ollama_running; then
        echo "ollama: already running"
        return
    fi

    echo "ollama: starting it, with its log in .evint/logs/ollama.log"
    mkdir -p "$(dirname "$OLLAMA_LOG_PATH")"
    nohup ollama serve >"$OLLAMA_LOG_PATH" 2>&1 &

    local waited=0
    while ! is_ollama_running; do
        if ((waited >= OLLAMA_WAIT)); then
            fail "ollama did not start in $OLLAMA_WAIT seconds: see its log"
        fi
        sleep 1
        waited=$((waited + 1))
    done
}

install_models() {
    echo "models: pulling those of ai.toml"
    "$VENV_PYTHON" main.py models pull
}


# Into a .part file first, so that a cut download is never used.
download() {
    local url="$1"
    local target="$2"

    curl --fail --silent --show-error --location --output "$target.part" "$url"
    mv "$target.part" "$target"
}

is_ollama_running() {
    curl --silent --output /dev/null "$OLLAMA_URL"
}

fail() {
    echo "error: $1" >&2
    exit 1
}


main "$@"
