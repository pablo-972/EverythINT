class EverythINTError(Exception):
    """Base exception for EverythINT."""


class ConfigError(EverythINTError):
    """Invalid or unreadable configuration."""
