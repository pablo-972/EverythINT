class EverythINTError(Exception):
    """Base exception for EverythINT."""


class ConfigError(EverythINTError):
    """Invalid configuration."""


class ModelError(EverythINTError):
    """A model did not answer, or not well."""


class AgentError(EverythINTError):
    """An agent cannot do what it is asked."""


class ToolError(EverythINTError):
    """A tool got no answer from its service."""
