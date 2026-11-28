from pathlib import Path


# Paths
ROOT_PATH = Path(__file__).resolve().parent.parent.parent
WORK_PATH = ROOT_PATH / ".evint"
DEFAULT_CONFIG_PATH = ROOT_PATH / "evint.toml"
EXAMPLE_CONFIG_PATH = ROOT_PATH / "evint.example.toml"
ENV_FILE_PATH = ROOT_PATH / ".env"

# Names inside the work folder
LOG_DIR_NAME = "logs"
LOG_FILE_NAME = "evint.log"
SQLITE_FILE_NAME = "evint.sqlite3"
