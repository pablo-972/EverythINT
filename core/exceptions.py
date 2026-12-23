from config.exceptions import EverythINTError
from core.tools.contract.models import Item


class ModelError(EverythINTError):
    """A model did not answer, or not well."""


class AgentError(EverythINTError):
    """An agent cannot do what it is asked."""


class ReportError(EverythINTError):
    """A report cannot be saved."""


class ToolError(EverythINTError):
    """A tool got no answer from its service, or only part of it."""

    def __init__(
        self,
        message: str,
        results: list[Item] | None = None,
    ) -> None:
        super().__init__(message)
        if results is None:
            results = []

        self.results = results
        """What it found before failing."""


class NetworkError(ToolError):
    """A request to a service got no answer, or an error code."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code
        """None when there was no answer, such as a timeout."""
