class EverythINTError(Exception):
    """Base exception for EverythINT."""


class ConfigError(EverythINTError):
    """Invalid or unreadable configuration."""


class ModelError(EverythINTError):
    """A language model could not be reached or gave no valid answer."""


class ToolError(EverythINTError):
    """A tool cannot be used or its service gave no valid answer."""
