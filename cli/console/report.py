from datetime import datetime

from rich import box
from rich.console import Console, Group, RenderableType
from rich.padding import Padding
from rich.table import Table
from rich.text import Text
from rich.tree import Tree

from core.report.models import (
    AgentReport,
    Found,
    Report,
    RoundEvaluation,
    StepReport,
    TaskReport,
)
from core.utils.text import describe_age


# Wider lines are hard to read, even on a wide terminal.
MAX_WIDTH = 100

# Values of one name and type in a step. The saved reports have all.
MAX_VALUES = 5

# Of "answer" and "stopped", the longest labels of a task.
LABEL_WIDTH = 7

# Before each step. Not a quote, as ruff thinks.
STEP_MARK = "›"  # noqa: RUF001

# In place of the number of a step that was remembered and not run.
REMEMBERED_MARK = "-"

NOT_CHECKED = "not checked: it is what the model knows, no tool found it"


def render_report(report: Report) -> str:
    """For a terminal, with colors when it has them. The same parts as the
    JSON: prompt, answer, planner, agents and stats."""
    console = Console(highlight=False)
    console.width = min(console.width, MAX_WIDTH)

    with console.capture() as capture:
        console.print(_render_section("Prompt", Text(report.request)))
        console.print()
        console.print(_render_section("Answer", _render_answer(report)))
        console.print()
        console.print(_render_section("Planner", _render_planner(report)))
        console.print()
        console.print(_render_section("Agents", _render_agents(report)))
        console.print()
        console.print(Text(_summarize(report), style="dim"))

    return capture.get().rstrip("\n")


def _render_section(title: str, content: RenderableType) -> RenderableType:
    return Group(
        Text(title, style="bold blue"),
        Text("─" * len(title), style="blue"),
        content,
    )


def _render_answer(report: Report) -> RenderableType:
    answer = report.answer
    mark = ("✗ ", "yellow")
    if answer.achieved:
        mark = ("✓ ", "green") if answer.checked else ("? ", "yellow")

    # A line per target, in line with the first.
    text = answer.text.replace("\n", "\n  ")
    parts: list[RenderableType] = [Text.assemble(mark, text)]
    if answer.missing:
        parts.append(Text(f"  missing: {answer.missing}", "yellow"))
    if not answer.checked:
        parts.append(Text(f"  {NOT_CHECKED}", "yellow"))
    return Group(*parts)


def _render_planner(report: Report) -> RenderableType:
    """One row per task it gave, by round, with its evaluation of the round
    in the first row."""
    table = Table(box=box.SIMPLE_HEAD, show_edge=False, pad_edge=False)
    table.add_column("Round", style="dim")
    table.add_column("Agent", style="cyan")
    table.add_column("Target", no_wrap=True)
    table.add_column("Missing", ratio=3, overflow="fold")
    table.add_column("Evaluation", ratio=2, overflow="fold")

    for round_ in report.planner:
        for index, task in enumerate(round_.tasks):
            # The round and its evaluation only in its first row.
            if index == 0:
                number = str(round_.round)
                evaluation = _describe_evaluation(round_.evaluation)
            else:
                number = ""
                evaluation = Text()

            # Text, so that what a model writes is never read as markup.
            table.add_row(
                number,
                task.agent,
                Text(task.target),
                Text(task.missing),
                evaluation,
            )

    return table


def _render_agents(report: Report) -> RenderableType:
    parts: list[RenderableType] = []
    for name, agent in report.agents.items():
        if parts:
            parts.append(Text())
        parts += [
            Text(name.capitalize(), style="bold cyan"),
            _indent(_render_agent(agent, report), 2),
        ]

    return Group(*parts)


def _render_agent(agent: AgentReport, report: Report) -> RenderableType:
    """Its tasks. What it found is in the step of the tool that found it."""
    parts: list[RenderableType] = []
    for index, task in enumerate(agent.tasks):
        if index:
            parts.append(Text())
        parts.append(_render_task(task, report.created_at))

    return Group(*parts)


def _render_found(found: Found) -> RenderableType:
    """A tree per name. The types have the same width in every tree, so that
    the values line up."""
    type_width = 0
    for types in found.values():
        for type_ in types:
            type_width = max(type_width, len(type_))

    trees = []
    for name, types in found.items():
        # Text, so that what a service returns is never read as markup.
        tree = Tree(Text(name, style="bold"), guide_style="dim")
        for type_, values in types.items():
            row = Table.grid(padding=(0, 2))
            row.add_column(width=type_width, style="dim")
            row.add_column(overflow="fold")
            row.add_row(type_, Text(_join_values(values)))
            tree.add(row)
        trees.append(tree)

    return Group(*trees)


def _render_task(task: TaskReport, now: datetime) -> RenderableType:
    """What it remembered, the steps it took and how it ended."""
    title = Text.assemble(
        (f"Round {task.round}", "dim"),
        " · ",
        (task.target, "bold"),
        "  ",
        (task.missing, "italic"),
    )
    parts: list[RenderableType] = [title]
    number = 0
    for step in task.steps:
        if step.remembered_at is not None:
            age = describe_age(step.remembered_at, now)
            parts.append(_indent(_render_remembered(step, age), 2))
            continue

        number += 1
        parts.append(_indent(_render_step(number, step), 2))

    if task.steps:
        parts.append(Text())
    closing = _build_details()
    closing.add_row("answer", _or_none(task.answer))
    if not task.checked:
        closing.add_row("", Text(NOT_CHECKED, style="yellow"))
    if task.stopped:
        closing.add_row("stopped", Text(task.stopped, style="red"))
    parts.append(_indent(closing, 2))

    return Group(*parts)


def _render_step(number: int, step: StepReport) -> RenderableType:
    """Which tool with what, why the model chose it, what the tool found and
    what the model saw in it."""
    details = _build_details()
    # Not in the line above: a long one leaves no room for the parameters.
    if step.error:
        details.add_row("error", Text(step.error, style="red"))
    details.add_row("why", Text(step.reason))
    if step.found:
        details.add_row("found", _render_found(step.found))
    details.add_row("saw", _or_none(step.seen))
    if step.leads:
        details.add_row("leads", Text(", ".join(step.leads)))

    return Group(_render_run(str(number), step), _indent(details, 4))


def _render_remembered(step: StepReport, age: str) -> RenderableType:
    """Only which tool with what, when it ran and what it found: what a
    model saw then was about another question."""
    details = _build_details()
    details.add_row("ran", Text(f"{age}, remembered"))
    if step.found:
        details.add_row("found", _render_found(step.found))
    return Group(_render_run(REMEMBERED_MARK, step), _indent(details, 4))


def _render_run(mark: str, step: StepReport) -> RenderableType:
    """The line of a tool with its parameters and its result."""
    line = Table.grid(expand=True, padding=(0, 2))
    line.add_column(ratio=1, overflow="fold")
    line.add_column(justify="right")
    line.add_row(
        Text.assemble(
            (f"{mark} {STEP_MARK} ", "dim"),
            (step.tool, "cyan"),
            "  ",
            _describe_params(step),
        ),
        _describe_outcome(step),
    )
    return line


def _build_details() -> Table:
    """Label and text, as in "why  the model chose it because..."."""
    details = Table.grid(padding=(0, 2))
    details.add_column(width=LABEL_WIDTH, style="dim", no_wrap=True)
    details.add_column(overflow="fold")
    return details


def _describe_params(step: StepReport) -> str:
    """name: value, lists joined by commas and params by dots. Without the
    ones left empty."""
    described = []
    for name, value in step.params.items():
        if value in ("", []):
            continue
        if isinstance(value, list):
            text = ", ".join(str(item) for item in value)
        else:
            text = str(value)
        described.append(f"{name}: {text}")

    return " · ".join(described)


def _describe_outcome(step: StepReport) -> Text:
    """Whether it failed, or how many results it gave."""
    if step.error:
        return Text("failed", style="red")
    if step.results == 1:
        return Text("1 result", style="dim")

    return Text(f"{step.results} results", style="dim")


def _describe_evaluation(evaluation: RoundEvaluation) -> Text:
    if evaluation.achieved:
        return Text("✓ achieved", style="green")

    return Text(f"✗ missing: {evaluation.missing}", style="yellow")


def _join_values(values: list[str]) -> str:
    shown = ", ".join(values[:MAX_VALUES])
    hidden = len(values) - MAX_VALUES
    if hidden <= 0:
        return shown

    return f"{shown} … and {hidden} more"


def _summarize(report: Report) -> str:
    stats = report.stats
    parts = [
        f"rounds: {stats.rounds}",
        f"tools run: {stats.tools_run}",
        f"results: {stats.results}",
        f"tokens: {stats.tokens:,}",
    ]
    return " · ".join(parts)


def _or_none(text: str) -> Text:
    """Text, so that what a model writes is never read as markup."""
    if not text:
        return Text("none", style="dim")

    return Text(text)


def _indent(renderable: RenderableType, spaces: int) -> RenderableType:
    return Padding(renderable, (0, 0, 0, spaces))
