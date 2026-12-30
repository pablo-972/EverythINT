#!/usr/bin/env bash
# Installs EvINT on Linux: the Python environment, subfinder, Chromium,
# Ollama and the models of ai.toml. Safe to run again: it skips what is
# already done.
set -euo pipefail


# --- Configuration ---------------------------------------------------------

ROOT_PATH="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK_PATH="$ROOT_PATH/.evint"
# Only while it installs: removed at the end.
DOWNLOAD_PATH="$WORK_PATH/downloads"
BIN_PATH="$WORK_PATH/bin"
# The files each program writes go in its folder here, not in the home folder.
TOOLS_PATH="$WORK_PATH/tools"

PYTHON_VERSION="3.12"
VENV_PATH="$ROOT_PATH/.venv"
VENV_PYTHON="$VENV_PATH/bin/python"

# Also in deploy/Dockerfile.evint and setup/install.ps1.
SUBFINDER_VERSION="2.17.0"
SUBFINDER_URL="https://github.com/projectdiscovery/subfinder/releases/download/v$SUBFINDER_VERSION"
SUBFINDER_PATH="$BIN_PATH/subfinder"
SUBFINDER_HOME="$TOOLS_PATH/subfinder"

# Not in ~/.cache. Its version is the one of the Playwright installed.
BROWSERS_PATH="$WORK_PATH/browsers"

OLLAMA_INSTALLER_URL="https://ollama.com/install.sh"
OLLAMA_URL="http://localhost:11434"
OLLAMA_LOG_PATH="$WORK_PATH/logs/ollama.log"
# Seconds to wait for Ollama after starting it.
OLLAMA_WAIT=30


# --- Main ------------------------------------------------------------------

main() {
    cd "$ROOT_PATH"

    test_python
    create_venv
    install_requirements
    install_subfinder
    install_chromium
    install_ollama
    start_ollama
    install_models
    remove_downloads

    echo "done: activate it with 'source .venv/bin/activate'"
}


# --- Python ----------------------------------------------------------------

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


# --- Subfinder -------------------------------------------------------------

install_subfinder() {
    if is_subfinder_installed; then
        echo "subfinder: already installed, version $SUBFINDER_VERSION"
        return
    fi

    echo "subfinder: installing version $SUBFINDER_VERSION in .evint/bin"
    local arch
    arch="$(get_arch)"
    local archive="subfinder_${SUBFINDER_VERSION}_linux_$arch.zip"
    local checksums="subfinder_${SUBFINDER_VERSION}_checksums.txt"
    local unpacked="$DOWNLOAD_PATH/subfinder_$SUBFINDER_VERSION"

    mkdir -p "$DOWNLOAD_PATH" "$BIN_PATH"
    download "$SUBFINDER_URL/$archive" "$DOWNLOAD_PATH/$archive"
    download "$SUBFINDER_URL/$checksums" "$DOWNLOAD_PATH/$checksums"
    check_sha256 "$DOWNLOAD_PATH/$archive" "$DOWNLOAD_PATH/$checksums"

    # Python unzips it, so that unzip is not needed.
    "$VENV_PYTHON" -m zipfile -e "$DOWNLOAD_PATH/$archive" "$unpacked"
    cp "$unpacked/subfinder" "$SUBFINDER_PATH.part"
    chmod +x "$SUBFINDER_PATH.part"
    mv "$SUBFINDER_PATH.part" "$SUBFINDER_PATH"
}

is_subfinder_installed() {
    if [[ ! -x "$SUBFINDER_PATH" ]]; then
        return 1
    fi

    local output
    if ! output="$(run_subfinder -version 2>&1)"; then
        return 1
    fi
    [[ "$output" == *"v$SUBFINDER_VERSION"* ]]
}

# With its files in .evint/tools/subfinder, not in ~/.config: it adds its
# own name to XDG_CONFIG_HOME.
run_subfinder() {
    mkdir -p "$SUBFINDER_HOME"
    HOME="$SUBFINDER_HOME" XDG_CONFIG_HOME="$TOOLS_PATH" \
        "$SUBFINDER_PATH" "$@"
}

# As the releases of Go name it.
get_arch() {
    case "$(uname -m)" in
        x86_64) echo "amd64" ;;
        aarch64 | arm64) echo "arm64" ;;
        *) fail "no subfinder for $(uname -m)" ;;
    esac
}


# --- Chromium --------------------------------------------------------------

# With its window: Playwright skips it if it is already there.
install_chromium() {
    echo "chromium: installing it in .evint/browsers"
    PLAYWRIGHT_BROWSERS_PATH="$BROWSERS_PATH" \
        "$VENV_PYTHON" -m playwright install --no-shell chromium
}


# --- Ollama ----------------------------------------------------------------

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

is_ollama_running() {
    curl --silent --output /dev/null "$OLLAMA_URL"
}


# --- Models ----------------------------------------------------------------

install_models() {
    echo "models: pulling those of ai.toml"
    "$VENV_PYTHON" main.py models pull
}


# --- Downloads -------------------------------------------------------------

# Into a .part file first, so that a cut download is never used.
download() {
    local url="$1"
    local target="$2"

    curl --fail --silent --show-error --location --output "$target.part" "$url"
    mv "$target.part" "$target"
}

# The file against the checksums of its release.
check_sha256() {
    local file="$1"
    local checksums="$2"
    local name
    name="$(basename "$file")"

    local expected
    expected="$(awk -v name="$name" '$2 == name { print $1 }' "$checksums")"
    if [[ -z "$expected" ]]; then
        fail "no checksum of $name in $(basename "$checksums")"
    fi

    local actual
    actual="$(sha256sum "$file" | awk '{ print $1 }')"
    if [[ "$actual" != "$expected" ]]; then
        fail "wrong checksum of $name: download it again"
    fi
}

remove_downloads() {
    if [[ ! -d "$DOWNLOAD_PATH" ]]; then
        return
    fi

    echo "downloads: removing .evint/downloads, no longer needed"
    rm -rf "$DOWNLOAD_PATH"
}


# --- Errors ----------------------------------------------------------------

fail() {
    echo "error: $1" >&2
    exit 1
}


main "$@"
