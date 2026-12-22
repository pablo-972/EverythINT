class EverythINTError(Exception):
    """Base exception for EverythINT."""


class ConfigError(EverythINTError):
    """Invalid configuration."""
