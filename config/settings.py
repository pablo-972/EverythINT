from typing import Final


# Environment variables
ENV_PREFIX = "EVINT_"
ENV_NESTED_DELIMITER = "__"

# Logging
LOGGER_NAME = "everythint"
LOG_FORMAT = "%(asctime)s %(levelname)-7s %(name)s: %(message)s"

# Defaults of the [log] section of evint.toml
# Final keeps the literal type, so it matches the LogLevel of the schema.
DEFAULT_LOG_LEVEL: Final = "INFO"

# Exit codes
EXIT_INTERRUPTED = 130
