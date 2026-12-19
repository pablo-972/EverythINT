# whois

Looks up the registration of a domain: its registrar, its holder, when it was
registered and when it expires, its name servers and its status.

| | |
| --- | --- |
| Module | `core/tools/domains/whois.py` |
| Parameters | `domain`: a domain, or a name inside it |
| Service | RDAP of each registry, or whois for the registries without it, without a key |
| Library | [asyncwhois](https://github.com/pogzyb/asyncwhois), with `network.client` and `network.proxy_url` |


## Results

All of them are in the name of the registered domain: `example.com` for
`www.example.com`.

| Type | Value |
| --- | --- |
| `registrar` | The company the domain was registered with: `MarkMonitor Inc.` |
| `holder` | Who registered it, often hidden: `REDACTED FOR PRIVACY` |
| `registered`, `expires` | A day: `1997-09-15` |
| `ns` | A name server, as in [dns](dns.md) |
| `registry_status` | A lock or state: `client transfer prohibited` |
| `status` | `not registered`, when the registry does not have it |

Of the holder only the name and the organization are kept, never its
address, phone or email.


## RDAP and Whois

RDAP is the JSON successor of whois, over HTTPS, so it goes through the
client of `Network`. Some registries have no RDAP, such as the ones of `.io`
and `.eu`: for them the tool asks whois, over port 43, with the proxy of
`Network` when there is one. The library reads both answers into the same
fields.

The registry of `.es` has no RDAP and only answers whois to the addresses it
has registered, so for those domains the tool ends without an answer after
`max_seconds`.

The library uses the list of suffixes it ships with, so it downloads nothing
and writes nothing outside the project.


## Settings

In `[tools.whois]` of `tools.toml`:

| Option | Default | Meaning |
| --- | --- | --- |
| `timeout_seconds` | 15 | Per request |
| `max_seconds` | 45 | The whole lookup: the list of servers, the registry and the registrar |


## Related Pages

- [Tools](README.md)
- [dns](dns.md)
- [The domains Agent](../agents/domains.md)
