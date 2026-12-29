from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field, create_model, model_validator
from pydantic.json_schema import SkipJsonSchema

from core.ai.agents.agent import Agent
from core.ai.chat import Chat
from core.models.search import Task
from core.utils.lists import unique
from core.utils.logger import get_logger


logger = get_logger(__name__)

PLAN = """\
Request of the user: {request}

Agents:
{agents}

Plan the tasks that answer the request. Answer in JSON:
- "reason": one sentence about what the request needs and which agents
  find it.
- "tasks": as few as possible, at most {max_tasks}. Each one has:
  - "agent": the agent that does it.
  - "target": what it investigates, copied exactly from the request.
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
- "reason": one sentence about which agents and targets can find what is
  missing.
- "tasks": as few as possible, at most {max_tasks}. Each one has:
  - "agent": the agent that does it.
  - "target": what it investigates, copied exactly from the request or the
    results.
"""


class Plan(BaseModel):
    # Before the tasks, so that the model thinks before it writes them.
    reason: str
    tasks: list[Task]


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
    return await _ask_plan(chat, prompt, agents, max_tasks, missing="")


async def replan_tasks(
    chat: Chat,
    agents: list[Agent],
    max_tasks: int,
    missing: str,
    done: list[Task],
) -> Plan:
    """New tasks for what the last round did not find."""
    done_tasks = unique(_describe_task(task) for task in done)
    prompt = REPLAN.format(
        missing=missing,
        done="; ".join(done_tasks),
        agents=_list_agents(agents),
        max_tasks=max_tasks,
    )
    return await _ask_plan(chat, prompt, agents, max_tasks, missing=missing)


async def _ask_plan(
    chat: Chat,
    prompt: str,
    agents: list[Agent],
    max_tasks: int,
    *,
    missing: str,
) -> Plan:
    """Tasks for the agents, with their targets checked, and with what the
    code sets."""
    plan_type = _build_plan_type(agents, max_tasks)
    plan = await chat.ask(prompt, plan_type)

    joined = _join_tasks(plan.tasks)
    targets = unique(task.target for task in joined)
    tasks = []
    for task in joined:
        others = [target for target in targets if target != task.target]
        changes = {"others": others, "missing": missing}
        tasks.append(task.model_copy(update=changes))
    plan = plan.model_copy(update={"tasks": tasks})

    described = [_describe_task(task) for task in plan.tasks]
    logger.info("plan: %s: %s", "; ".join(described), plan.reason)
    return plan


def _join_tasks(tasks: list[Task]) -> list[Task]:
    """One task per agent and target, or they would repeat their searches."""
    joined: dict[tuple[str, str], Task] = {}
    for task in tasks:
        key = (task.agent, task.target)
        if key not in joined:
            joined[key] = task

    return list(joined.values())


def _describe_task(task: Task) -> str:
    return f"{task.agent} on {task.target}"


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
        # Set by the code, so the model does not see them.
        others=(SkipJsonSchema[list[str]], []),
        missing=(SkipJsonSchema[str], ""),
    )
    tasks_type: Any = Annotated[
        list[task_type],
        Field(min_length=1, max_length=max_tasks),
    ]
    return create_model("Plan", __base__=Plan, tasks=tasks_type)
