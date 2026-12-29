from core.ai.agents.agent import Agent
from core.tools.domains.crtsh import crtsh
from core.tools.domains.dns import dns
from core.tools.domains.domain import clean_domain
from core.tools.domains.subfinder import subfinder
from core.tools.domains.whois import whois
from core.tools.ips.address import clean_ip
from core.tools.ips.ip_whois import ip_whois
from core.tools.ips.reverse_dns import reverse_dns


# Every agent the planner may launch. Each also needs its [agents.<name>] in
# ai.toml. Their descriptions have no examples: small models plan tasks on
# them.
AGENTS = (
    Agent(
        name="domains",
        description=(
            "Answers questions about a domain or one of its names: its IP "
            "addresses, mail servers, name servers, TXT records, mail "
            "protection, who registered it and when it expires, and its "
            "subdomains."
        ),
        tools=(crtsh, subfinder, dns, whois),
        clean_target=clean_domain,
    ),
    Agent(
        name="ips",
        description=(
            "Answers questions about a public IP address, IPv4 or IPv6: who "
            "holds it, the block it is in, its country, when it was "
            "registered and its hostname."
        ),
        tools=(ip_whois, reverse_dns),
        clean_target=clean_ip,
    ),
)
