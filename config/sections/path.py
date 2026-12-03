from pathlib import Path


ROOT_PATH = Path(__file__).resolve().parent.parent.parent
ENV_FILE_PATH = ROOT_PATH / ".env"

# User files
USER_PATH = ROOT_PATH / "config" / "user"
CONFIG_PATHS = (
    USER_PATH / "evint.toml",
    USER_PATH / "ai.toml",
)

# Work folder
WORK_PATH = ROOT_PATH / ".evint"
LOG_PATH = WORK_PATH / "logs"
