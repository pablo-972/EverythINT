from pathlib import Path


# Filenames
CONFIG_FILENAME = "evint.toml"
EXAMPLE_CONFIG_FILENAME = "evint.example.toml"
ENV_FILENAME = ".env"

# Project
ROOT_PATH = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT_PATH / CONFIG_FILENAME
EXAMPLE_CONFIG_PATH = ROOT_PATH / EXAMPLE_CONFIG_FILENAME
ENV_FILE_PATH = ROOT_PATH / ENV_FILENAME

# Work folder: state, logs and caches, kept inside the project
WORK_PATH = ROOT_PATH / ".evint"
LOG_PATH = WORK_PATH / "logs"
LOG_FILENAME = "evint.log"
