from core.ai.agents.loop import Agent
from core.tools.domains.crtsh import crtsh
from core.tools.domains.dns import dns
from core.tools.domains.domain import clean_domain


# Every agent the planner may launch. Each also needs its [agents.<name>] in
# ai.toml.
AGENTS = (
    Agent(
        name="domains",
        description=(
            "Finds the subdomains of a domain and their DNS records: IP "
            "addresses, mail servers and services. Its target is a domain, "
            "such as example.com."
        ),
        tools=(crtsh, dns),
        clean_target=clean_domain,
    ),
)
