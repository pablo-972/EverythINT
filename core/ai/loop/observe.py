from pydantic import BaseModel

from core.ai.loop.context import Context


OBSERVE = """
Look at the results. Answer in JSON:
- "answer": what they say about the request, in a few sentences, without
  inventing anything.
- "is_answered": true if that is all the request asks for, or if it was looked
  for and there is nothing. False if a tool can still find something it asks.
"""


class Observation(BaseModel):
    answer: str
    is_answered: bool


async def observe(context: Context) -> Observation:
    """What the model sees in the results, and whether it is done."""
    return await context.ask(OBSERVE, Observation)
