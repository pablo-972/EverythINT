from core.ai.agents import domains
from core.ai.agents.loop.models import Agent


# Every agent the planner may launch. A new agent is one more line.
AGENTS: tuple[Agent, ...] = (domains.AGENT,)
