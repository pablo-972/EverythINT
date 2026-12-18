from typing import Annotated, Any, Literal

from pydantic import Field, create_model, model_validator

from core.ai.agents.loop import Agent
from core.ai.chat import Chat
from core.ai.planning.models import Plan, Task
from core.utils.logger import get_logger


logger = get_logger(__name__)

PLAN = """\
Request of the user: {request}

Agents:
{agents}

Plan the tasks that answer the request. Answer in JSON:
- "tasks": as few as possible, at most {max_tasks}. Each one has:
  - "agent": the agent that does it.
  - "target": what it investigates, copied exactly from the request.
  - "objective": everything the request asks of this agent, in one
    sentence, and nothing it does not ask.
"""

REPLAN = """\
Still missing: {missing}

Already done: {done}
An agent on a target it already looked at starts from what it found there,
so plan it again only for something it did not look for. Another target can
be one of the names the agents found and did not look into.

Agents:
{agents}

Plan new tasks only for what is missing. Answer in JSON:
- "tasks": as few as possible, at most {max_tasks}. Each one has:
  - "agent": the agent that does it.
  - "target": what it investigates, copied exactly from the request or the
    results.
  - "objective": everything that is still missing for this agent, in one
    sentence, and nothing else.
"""


async def plan_tasks(
    chat: Chat,
    agents: list[Agent],
    max_tasks: int,
    request: str,
) -> Plan:
    """The first tasks for the agents."""
    prompt = PLAN.format(
        request=request,
        agents=_list_agents(agents),
        max_tasks=max_tasks,
    )
    return await _ask_plan(chat, prompt, agents, max_tasks)


async def replan_tasks(
    chat: Chat,
    agents: list[Agent],
    max_tasks: int,
    missing: str,
    done: list[Task],
) -> Plan:
    """New tasks for what the last round did not find."""
    done_tasks = []
    for task in done:
        described = f"{task.agent} on {task.target}"
        if described not in done_tasks:
            done_tasks.append(described)

    prompt = REPLAN.format(
        missing=missing,
        done="; ".join(done_tasks),
        agents=_list_agents(agents),
        max_tasks=max_tasks,
    )
    return await _ask_plan(chat, prompt, agents, max_tasks)


async def _ask_plan(
    chat: Chat,
    prompt: str,
    agents: list[Agent],
    max_tasks: int,
) -> Plan:
    """Tasks for the agents, with their targets checked."""
    plan_type = _build_plan_type(agents, max_tasks)
    plan = await chat.ask(prompt, plan_type)
    plan = plan.model_copy(update={"tasks": _join_tasks(plan.tasks)})

    tasks = [f"{task.agent} on {task.target}" for task in plan.tasks]
    logger.info("plan: %s", "; ".join(tasks))
    return plan


def _join_tasks(tasks: list[Task]) -> list[Task]:
    """One task per agent and target, or they would repeat their searches:
    the objectives of the repeated ones are added to the first, which keeps
    its place."""
    joined: dict[tuple[str, str], Task] = {}
    for task in tasks:
        key = (task.agent, task.target)
        if key not in joined:
            joined[key] = task
            continue

        first = joined[key]
        # Not validated again: max_length is for what the model writes.
        objective = f"{first.objective} {task.objective}"
        joined[key] = first.model_copy(update={"objective": objective})

    return list(joined.values())


def _list_agents(agents: list[Agent]) -> str:
    lines = [f"- {agent.name}: {agent.description}" for agent in agents]
    return "\n".join(lines)


def _build_plan_type(agents: list[Agent], max_tasks: int) -> type[Plan]:
    """Plan with only these agents, and targets that each one can take."""
    by_name = {agent.name: agent for agent in agents}

    def check_target(task: Task) -> Task:
        clean_target = by_name[task.agent].clean_target
        task.target = clean_target(task.target)
        return task

    # Types built at run time, which mypy cannot check.
    agent_type: Any = Literal[*by_name]
    target_validator: Any = model_validator(mode="after")(check_target)
    task_type: Any = create_model(
        "Task",
        __base__=Task,
        __validators__={"check_target": target_validator},
        agent=agent_type,
    )
    tasks_type: Any = Annotated[
        list[task_type],
        Field(min_length=1, max_length=max_tasks),
    ]
    return create_model("Plan", __base__=Plan, tasks=tasks_type)
