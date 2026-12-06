from pathlib import Path


ROOT_PATH = Path(__file__).resolve().parent.parent.parent
ENV_FILE_PATH = ROOT_PATH / ".env"

# User files: the examples are the defaults, and the others change them
USER_PATH = ROOT_PATH / "config" / "user"
DEFAULT_CONFIG_PATHS = (
    USER_PATH / "evint.example.toml",
    USER_PATH / "ai.example.toml",
    USER_PATH / "tools.example.toml",
)
CONFIG_PATHS = (
    USER_PATH / "evint.toml",
    USER_PATH / "ai.toml",
    USER_PATH / "tools.toml",
)

# Work folder
WORK_PATH = ROOT_PATH / ".evint"
LOG_PATH = WORK_PATH / "logs"

# What the user keeps
REPORTS_PATH = ROOT_PATH / "reports"
