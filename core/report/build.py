from datetime import UTC, datetime

from core.models.findings import Finding
from core.models.results import Item
from core.models.search import SearchResult, TaskResult
from core.report.models import (
    AgentReport,
    Answer,
    Found,
    PlannedTask,
    Report,
    Round,
    RoundEvaluation,
    Stats,
    StepReport,
    TaskReport,
)
from core.utils.lists import unique


def build_report(search: SearchResult) -> Report:
    evaluation = search.evaluation
    return Report(
        request=search.request,
        created_at=datetime.now(UTC),
        answer=Answer(
            text=search.answer,
            achieved=evaluation.is_achieved,
            missing=evaluation.missing,
            checked=search.is_checked,
        ),
        planner=_build_rounds(search),
        agents=_build_agents(search),
        stats=_build_stats(search),
    )


def _build_rounds(search: SearchResult) -> list[Round]:
    rounds = []
    for number, evaluation in enumerate(search.evaluations, start=1):
        tasks = []
        for task_result in search.tasks:
            if task_result.round != number:
                continue

            task = task_result.task
            planned = PlannedTask(
                agent=task.agent,
                target=task.target,
                missing=task.missing,
            )
            tasks.append(planned)

        rounds.append(
            Round(
                round=number,
                tasks=tasks,
                evaluation=RoundEvaluation(
                    achieved=evaluation.is_achieved,
                    missing=evaluation.missing,
                ),
            ),
        )

    return rounds


def _build_agents(search: SearchResult) -> dict[str, AgentReport]:
    """In the order the agents first ran."""
    by_agent: dict[str, list[TaskResult]] = {}
    for task_result in search.tasks:
        agent = task_result.task.agent
        if agent not in by_agent:
            by_agent[agent] = []
        by_agent[agent].append(task_result)

    agents = {}
    for agent, tasks in by_agent.items():
        agents[agent] = AgentReport(
            found=_group_items(_list_items(tasks)),
            tasks=[_build_task(task) for task in tasks],
        )

    return agents


def _group_items(items: list[Item]) -> Found:
    """Sorted by name and type, with each value once."""
    values: dict[tuple[str, str], list[str]] = {}
    for item in unique(items):
        key = (item.name, item.type)
        if key not in values:
            values[key] = []
        values[key].append(item.value)

    found: Found = {}
    for name, type_ in sorted(values):
        if name not in found:
            found[name] = {}
        found[name][type_] = values[(name, type_)]

    return found


def _build_task(task_result: TaskResult) -> TaskReport:
    result = task_result.result
    return TaskReport(
        round=task_result.round,
        target=task_result.task.target,
        missing=task_result.task.missing,
        steps=[_build_step(finding) for finding in result.findings],
        answer=result.answer,
        checked=result.is_checked,
        stopped=result.error,
    )


def _build_step(finding: Finding) -> StepReport:
    run = finding.result
    return StepReport(
        tool=run.tool,
        remembered_at=finding.remembered_at,
        reason=finding.reason,
        params=run.params,
        results=len(run.results),
        error=run.error,
        seen=finding.seen,
        leads=finding.leads,
        found=_group_items(run.results),
    )


def _build_stats(search: SearchResult) -> Stats:
    tools_run = 0
    for task_result in search.tasks:
        for finding in task_result.result.findings:
            if not finding.is_remembered:
                tools_run += 1

    return Stats(
        rounds=len(search.evaluations),
        tools_run=tools_run,
        results=len(_list_items(search.tasks)),
        tokens=search.tokens,
    )


def _list_items(tasks: list[TaskResult]) -> list[Item]:
    """Every result the tasks found or remembered, in order, each once."""
    items: list[Item] = []
    for task_result in tasks:
        for finding in task_result.result.findings:
            items += finding.result.results

    return unique(items)
