from core.ai.agents.models import Agent
from core.tools.domains.crtsh import crtsh
from core.tools.domains.dns import dns
from core.tools.domains.domain import clean_domain
from core.tools.domains.subfinder import subfinder
from core.tools.domains.whois import whois


# Every agent the planner may launch. Each also needs its [agents.<name>] in
# ai.toml.
AGENTS = (
    Agent(
        name="domains",
        description=(
            "Answers questions about a domain or one of its names, such as "
            "example.com or www.example.com: its IP addresses, mail servers, "
            "name servers, TXT records, mail protection, who registered it "
            "and when it expires, and its subdomains."
        ),
        tools=(crtsh, subfinder, dns, whois),
        clean_target=clean_domain,
    ),
)
