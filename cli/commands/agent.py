import argparse
import asyncio
import json

from cli.options import load_settings_from_args
from config.sections.ai import ProviderSettings
from config.sections.path import LOG_PATH
from core.utils.logger import setup_logging


def add_agent_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("name", choices=["domains"])
    parser.add_argument("target")
    parser.add_argument("request", help="What to find, in your own words")


def agent(args: argparse.Namespace) -> None:
    # LiteLLM takes seconds to load, only this command waits for it.
    from core.ai.agent import run_agent
    from core.ai.agents import domains

    settings = load_settings_from_args(args)
    setup_logging(level=settings.log.level, log_dir=LOG_PATH)

    model = settings.agents.domains.model
    provider = settings.providers.get(model.provider, ProviderSettings())
    result = asyncio.run(
        run_agent(
            domains.AGENT,
            args.target,
            args.request,
            model=model,
            provider=provider,
        ),
    )

    for step in result.steps:
        print()
        print(f"{step.tool} {json.dumps(step.params)}")
        for item in step.results:
            print(f"  {item.name}  {item.type}  {item.value}")
        if step.error:
            print(f"  failed: {step.error}")

    print()
    print(result.observation.answer)
    if not result.observation.is_answered:
        print("(the agent stopped before answering everything)")
