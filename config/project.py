from pathlib import Path


# Project
ROOT_PATH = Path(__file__).resolve().parent.parent
ENV_FILE_PATH = ROOT_PATH / ".env"

# User files: everything a user changes, except the secrets of .env
USER_PATH = ROOT_PATH / "config" / "user"
CONFIG_PATHS = (
    USER_PATH / "evint.toml",
    USER_PATH / "tools.toml",
    USER_PATH / "ai.toml",
)

# Work folder: state, logs and caches, kept inside the project
WORK_PATH = ROOT_PATH / ".evint"
LOG_PATH = WORK_PATH / "logs"
LOG_FILENAME = "evint.log"

# Environment variables
ENV_PREFIX = "EVINT_"
ENV_NESTED_DELIMITER = "__"

# Logging
LOGGER_NAME = "everythint"
LOG_FORMAT = "%(asctime)s %(levelname)-7s %(name)s: %(message)s"

# Exit codes
EXIT_INTERRUPTED = 130

# Tools
CRTSH_URL = "https://crt.sh/"
# Seconds before the second try of a request. Each next wait is double.
HTTP_RETRY_DELAY = 2.0

# Sent to the model after an invalid answer
RETRY_INSTRUCTION = (
    "Your answer is not valid:\n{errors}\n"
    "Answer again, following the JSON schema."
)
