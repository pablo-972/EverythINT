"""The models of ai.toml that run in Ollama: pulled and removed through its
API, so that the same works on this machine and in docker-compose."""

from collections.abc import Callable

import httpx
from ollama import AsyncClient, ResponseError

from config.settings import Settings
from core.exceptions import ModelError
from core.utils.lists import unique


# The providers of LiteLLM that are Ollama.
OLLAMA_PROVIDERS = ("ollama_chat", "ollama")

# Ollama's name of a model without a tag.
DEFAULT_TAG = "latest"

# What its library raises: an answer with an error, Ollama not running, and a
# connection that is cut.
OLLAMA_ERRORS = (ResponseError, ConnectionError, httpx.HTTPError)

# The model, and how much of it is downloaded and of how much, in bytes. Both
# are 0 while Ollama does not know them yet.
Progress = Callable[[str, int, int], None]


def find_ollama_models(settings: Settings) -> list[str]:
    """Those of the planner and of every agent, without repeating them."""
    names = [settings.planner.name]
    for agent in settings.agents.values():
        names.append(agent.name)

    models = []
    for name in names:
        provider, _, model = name.partition("/")
        if provider in OLLAMA_PROVIDERS:
            models.append(_add_tag(model))

    return unique(models)


async def pull_models(settings: Settings, on_progress: Progress) -> list[str]:
    """Those Ollama does not have yet, and returns them."""
    client = AsyncClient(host=_find_host(settings))
    installed = await _list_installed(client)

    pulled = []
    for model in find_ollama_models(settings):
        if model in installed:
            continue
        await _pull(client, model, on_progress)
        pulled.append(model)

    return pulled


async def remove_models(settings: Settings, models: list[str]) -> list[str]:
    """Those given, or those of ai.toml without any. Returns the ones Ollama
    had."""
    if not models:
        models = find_ollama_models(settings)

    client = AsyncClient(host=_find_host(settings))
    installed = await _list_installed(client)

    removed = []
    for model in unique(_add_tag(model) for model in models):
        if model not in installed:
            continue
        try:
            await client.delete(model)
        except OLLAMA_ERRORS as exc:
            reason = _describe_failure(exc)
            raise ModelError(f"cannot remove {model}: {reason}") from exc
        removed.append(model)

    return removed


def _add_tag(model: str) -> str:
    if ":" in model:
        return model

    return f"{model}:{DEFAULT_TAG}"


def _find_host(settings: Settings) -> str | None:
    """The api_base of the first section of Ollama in [providers]. None:
    the one of the library, http://localhost:11434."""
    for provider in OLLAMA_PROVIDERS:
        section = settings.providers.get(provider)
        if section is not None and section.api_base is not None:
            return section.api_base

    return None


async def _list_installed(client: AsyncClient) -> list[str]:
    try:
        answer = await client.list()
    except OLLAMA_ERRORS as exc:
        reason = _describe_failure(exc)
        raise ModelError(f"cannot reach Ollama: {reason}") from exc

    installed = []
    for model in answer.models:
        if model.model is not None:
            installed.append(model.model)

    return installed


async def _pull(client: AsyncClient, model: str, on_progress: Progress) -> None:
    try:
        async for part in await client.pull(model, stream=True):
            completed = 0
            if part.completed is not None:
                completed = part.completed
            total = 0
            if part.total is not None:
                total = part.total
            on_progress(model, completed, total)
    except OLLAMA_ERRORS as exc:
        reason = _describe_failure(exc)
        raise ModelError(f"cannot pull {model}: {reason}") from exc


def _describe_failure(exc: Exception) -> str:
    if isinstance(exc, ResponseError):
        return exc.error

    # Timeouts have no message.
    return str(exc) or type(exc).__name__
