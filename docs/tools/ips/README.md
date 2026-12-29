# IP Tools

The tools that look into an IP address, in `core/tools/ips/`. The
[ips](../../ai/agents/ips.md) agent uses them.

| Tool | Finds | Service |
| --- | --- | --- |
| [ip_whois](ip_whois.md) | Block, holder, contacts, country and date of an IP address | RDAP of each registry |
| [reverse_dns](reverse_dns.md) | Hostname of an IP address | DNS over HTTPS |

`address.py` has what they share: `IpAddress`, the type of their parameters,
and `IpResult`, the types of their results. Only public addresses are taken,
and they are written as the registries do: `2001:DB8::1` as `2001:db8::1`.


## Related Pages

- [Tools](../README.md)
- [The ips Agent](../../ai/agents/ips.md)
- [Problems with the IP tools](../../troubleshooting/tools.md#ips)
