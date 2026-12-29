# Domain Tools

The tools that look into a domain, in `core/tools/domains/`. The
[domains](../../ai/agents/domains.md) agent uses them.

| Tool | Finds | Service |
| --- | --- | --- |
| [crtsh](crtsh.md) | Subdomains, and other domains in the same certificates | crt.sh |
| [subfinder](subfinder.md) | Subdomains, from many public sources at once | A program, with its sources |
| [dns](dns.md) | A, AAAA, MX, NS, TXT, SOA, CAA and DMARC records | DNS over HTTPS |
| [whois](whois.md) | Registrar, holder and how to reach it, dates and status of the registration | RDAP or whois of each registry |

`domain.py` has what they share: `Domain`, the type of their parameters, and
`DomainResult`, the types of their results. A domain is cleaned before it is
used: in small letters, without the last dot, and `españa.es` as
`xn--espaa-rta.es`.


## Related Pages

- [Tools](../README.md)
- [The domains Agent](../../ai/agents/domains.md)
- [Problems with the domain tools](../../troubleshooting/tools.md#domains)
