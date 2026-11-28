# Defaults of [providers]: a local Ollama
DEFAULT_PROVIDER = "ollama"
DEFAULT_OLLAMA_BASE_URL = "http://localhost:11434/v1"

# Defaults of each [providers.*] section
# Timeouts (seconds)
DEFAULT_PROVIDER_TIMEOUT = 120.0
DEFAULT_PROVIDER_MAX_RETRIES = 2

# Defaults of each [models.*] role
DEFAULT_TEMPERATURE = 0.0
# Small model for intake, selector, params and extractor.
DEFAULT_SLM_MODEL = "qwen3:4b"
# The report needs a larger model than the other roles.
DEFAULT_REPORT_MODEL = "qwen3:8b"
