"""The models of ai.toml that run in Ollama: pulled and removed through its
API, so that the same works on this machine and in docker-compose."""

from collections.abc import Callable

from ollama import AsyncClient, ResponseError

from config.settings import Settings
from core.exceptions import ModelError


# The providers of LiteLLM that are Ollama.
OLLAMA_PROVIDERS = ("ollama_chat", "ollama")

# Ollama's name of a model without a tag.
DEFAULT_TAG = "latest"

# The model, and how much of it is downloaded and of how much, in bytes. Both
# are 0 while Ollama does not know them yet.
Progress = Callable[[str, int, int], None]


def find_local_models(settings: Settings) -> list[str]:
    """Those of the planner and of every agent, without repeating them."""
    names = [settings.planner.name]
    for agent in settings.agents.values():
        names.append(agent.name)

    models: list[str] = []
    for name in names:
        provider, _, model = name.partition("/")
        if provider not in OLLAMA_PROVIDERS:
            continue
        model = _add_tag(model)
        if model not in models:
            models.append(model)

    return models


async def pull_models(settings: Settings, on_progress: Progress) -> list[str]:
    """Those Ollama does not have yet, and returns them."""
    client = AsyncClient(host=_find_host(settings))
    installed = await _list_installed(client)

    pulled = []
    for model in find_local_models(settings):
        if model in installed:
            continue
        await _pull(client, model, on_progress)
        pulled.append(model)

    return pulled


async def remove_models(settings: Settings, models: list[str]) -> list[str]:
    """Those given, or those of ai.toml without any. Returns the ones Ollama
    had."""
    if not models:
        models = find_local_models(settings)

    client = AsyncClient(host=_find_host(settings))
    installed = await _list_installed(client)

    removed = []
    for model in models:
        model = _add_tag(model)
        if model not in installed:
            continue
        try:
            await client.delete(model)
        except ResponseError as exc:
            raise ModelError(f"cannot remove {model}: {exc.error}") from exc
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
    except ConnectionError as exc:
        raise ModelError(f"cannot reach Ollama: {exc}") from exc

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
    except ResponseError as exc:
        raise ModelError(f"cannot pull {model}: {exc.error}") from exc
