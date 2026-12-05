from core.ai.agent import Agent
from core.tools.domains.crtsh import crtsh
from core.tools.domains.dns import dns
from core.tools.domains.names import clean_domain


AGENT = Agent(
    name="domains",
    tools=(crtsh, dns),
    clean_target=clean_domain,
)
