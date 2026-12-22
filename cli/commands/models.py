import argparse
import asyncio

from rich.progress import DownloadColumn, Progress, TaskID

from config.load import load_settings


def add_models_arguments(parser: argparse.ArgumentParser) -> None:
    subparsers = parser.add_subparsers(dest="action", required=True)

    pull = subparsers.add_parser(
        "pull",
        help="Pull the models of ai.toml that Ollama does not have",
    )
    remove = subparsers.add_parser(
        "remove",
        aliases=["rm"],
        help="Remove models from Ollama",
    )

    remove.add_argument(
        "models",
        nargs="*",
        help="Such as qwen3.5:2b (default: those of ai.toml)",
    )

    pull.set_defaults(run=pull_command)
    remove.set_defaults(run=remove_command)


def pull_command(args: argparse.Namespace) -> None:
    # The library of Ollama takes time to load: only these commands wait for it.
    from core.setup.local_models import pull_models

    settings = load_settings()

    columns = Progress.get_default_columns()
    with Progress(*columns, DownloadColumn(), transient=True) as bar:
        tasks: dict[str, TaskID] = {}

        def show(model: str, completed: int, total: int) -> None:
            if model not in tasks:
                tasks[model] = bar.add_task(model, total=None)
            if total:
                bar.update(tasks[model], completed=completed, total=total)

        pulled = asyncio.run(pull_models(settings, show))

    if not pulled:
        print("every model is already in Ollama")
    for model in pulled:
        print(f"pulled: {model}")


def remove_command(args: argparse.Namespace) -> None:
    from core.setup.local_models import remove_models

    settings = load_settings()

    removed = asyncio.run(remove_models(settings, args.models))

    if not removed:
        print("none of them is in Ollama")
    for model in removed:
        print(f"removed: {model}")
