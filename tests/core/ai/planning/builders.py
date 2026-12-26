from typing import Any

from core.ai.agents.models import Agent, AgentResult
from core.ai.planning.models import Task, TaskResult
from core.tools.domains.domain import clean_domain


def make_agent(name: str = "domains") -> Agent:
    return Agent(
        name=name,
        description=f"Finds {name}.",
        tools=(),
        clean_target=clean_domain,
    )


def make_agent_result(**changes: Any) -> AgentResult:
    values: dict[str, Any] = {
        "steps": [],
        "answer": "nothing",
        "leads": [],
        "tokens": 100,
    }
    return AgentResult(**{**values, **changes})


def make_task_result(
    target: str = "example.com",
    *,
    agent: str = "domains",
    round_: int = 1,
    missing: str = "",
    **result: Any,
) -> TaskResult:
    return TaskResult(
        task=Task(
            agent=agent,
            target=target,
            question="the IP",
            missing=missing,
        ),
        round=round_,
        result=make_agent_result(**result),
    )
