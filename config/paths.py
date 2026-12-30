from pathlib import Path


ROOT_PATH = Path(__file__).resolve().parent.parent
ENV_FILE_PATH = ROOT_PATH / ".env"

# The configuration: the same files in both folders. The defaults come with
# EvINT, and the user's files only hold what they change.
CONFIG_FILES = ("evint.toml", "ai.toml", "tools.toml")
DEFAULTS_PATH = ROOT_PATH / "config" / "defaults"
USER_PATH = ROOT_PATH / "config" / "user"

# Work folder
WORK_PATH = ROOT_PATH / ".evint"
LOG_PATH = WORK_PATH / "logs"
DB_PATH = WORK_PATH / "db" / "evint.db"
# The full report of every search, saved without asking for it.
SEARCHES_PATH = WORK_PATH / "searches"
# Chromium, where setup/ puts it with Playwright.
BROWSERS_PATH = WORK_PATH / "browsers"
# Programs that tools run, such as subfinder, and what each one writes.
BIN_PATH = WORK_PATH / "bin"
TOOLS_PATH = WORK_PATH / "tools"

# What the user keeps
REPORTS_PATH = ROOT_PATH / "reports"
