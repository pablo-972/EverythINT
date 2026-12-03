from core.ai.agent import Agent
from core.tools.domains import crtsh, dns
from core.tools.domains.names import clean_domain


AGENT = Agent(
    name="domains",
    tools=(crtsh.TOOL, dns.TOOL),
    clean_target=clean_domain,
)
