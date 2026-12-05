import argparse
import asyncio
import json

from core.orchestrator import run_agent
from core.tools.tool import ToolResult
from core.ai.loop.observe import Observation


def add_agent_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("name", help="Agent to run, such as domains")
    parser.add_argument("target", help="What to investigate, such as a domain")
    parser.add_argument("request", help="What to find, in your own words")
    parser.set_defaults(run=run_agent_command)


def run_agent_command(args: argparse.Namespace) -> None:
    result = asyncio.run(
        run_agent(
            args.name, 
            args.target, 
            args.request, 
            args.log_level
        ),
    )

    if result.error:
        print()
        print(f"stopped: {result.error}")

    _print_steps(result.steps)
    _print_answer(result.observation)

    print()
    print(f"{result.tokens} tokens")


def _print_steps(steps: list[ToolResult]) -> None:
    for step in steps:
        print()
        print(f"{step.tool} {json.dumps(step.params)}")

        for item in step.results:
            print(f"  {item.name}  {item.type}  {item.value}")
        if step.error:
            print(f"  failed: {step.error}")


def _print_answer(observation: Observation) -> None:
    print()
    print(observation.answer)
    
    if not observation.is_answered:
        print("(the agent stopped before answering everything)")