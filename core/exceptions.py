class EverythINTError(Exception):
    """Base exception for EverythINT."""


class ConfigError(EverythINTError):
    """Invalid configuration."""


class ModelError(EverythINTError):
    """A model did not answer, or not well."""
