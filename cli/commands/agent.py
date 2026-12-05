import argparse
import asyncio
import json

from core.orchestrator import run_agent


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
