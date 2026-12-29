from dns import rdatatype, reversename

from config.sections.tools import DnsSettings
from core.tools.contract.models import Item
from core.tools.contract.tool import tool
from core.tools.gateways.network import Network
from core.tools.gateways.resolver import ask_dns
from core.tools.ips.address import IpAddress, IpResult


@tool
async def reverse_dns(
    network: Network,
    settings: DnsSettings,
    ip: IpAddress,
) -> list[Item]:
    """Finds the hostname of an IP address, such as mail.example.com: it
    tells what the machine is for and which domain it belongs to. Not every
    address has one.

    Args:
        ip: The public IP address, IPv4 or IPv6, such as 1.1.1.1.
    """
    # 1.2.3.4 is asked as 4.3.2.1.in-addr.arpa.
    name = reversename.from_address(ip)
    answer = await ask_dns(network, settings, name, "PTR")

    items = []
    for rrset in answer.answer:
        # A CNAME on the way is not kept.
        if rrset.rdtype != rdatatype.PTR:
            continue
        for record in rrset:
            hostname = record.target.to_text(omit_final_dot=True)
            items.append(Item(name=ip, type=IpResult.HOSTNAME, value=hostname))

    return items
