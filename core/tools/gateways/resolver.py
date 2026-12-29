import httpx2
from dns import asyncquery, message, rcode
from dns.exception import DNSException
from dns.name import Name

from config.sections.tools import DnsSettings
from core.exceptions import ToolError
from core.tools.gateways.network import Network, describe_failure


async def ask_dns(
    network: Network,
    settings: DnsSettings,
    name: str | Name,
    record_type: str,
) -> message.Message:
    """The answer of the DNS server, over HTTPS. A name that does not exist
    is an answer too, with the status NXDOMAIN. Any other status that is not
    good, or no answer, is a ToolError."""
    try:
        # Also in the try: it fails with a name too long for DNS.
        query = message.make_query(name, record_type)
        answer = await asyncquery.https(
            query,
            settings.url,
            timeout=settings.timeout_seconds,
            client=network.client,
        )
    except DNSException as exc:
        raise ToolError(str(exc)) from exc
    except httpx2.HTTPError as exc:
        raise ToolError(describe_failure(exc)) from exc
    except ValueError as exc:
        # An answer that is not 2xx, whose next lines are its whole body.
        raise ToolError(str(exc).splitlines()[0]) from exc

    status = answer.rcode()
    if status not in (rcode.NOERROR, rcode.NXDOMAIN):
        raise ToolError(f"DNS status {rcode.to_text(status)}")

    return answer
