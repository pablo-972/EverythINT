from typing import Any


class EverythINTError(Exception):
    """Base exception for EverythINT."""


class ConfigError(EverythINTError):
    """Invalid configuration."""


class ModelError(EverythINTError):
    """A model did not answer, or not well."""


class AgentError(EverythINTError):
    """An agent cannot do what it is asked."""


class ToolError(EverythINTError):
    """A tool got no answer from its service, or only part of it."""

    def __init__(self, message: str, results: list[Any] | None = None) -> None:
        super().__init__(message)
        if results is None:
            results = []
        self.results = results
        """What it found before failing."""
