# ip_whois

Looks up who holds an IP address: the block it is in, the name the registry
gives it, the organization that holds it, who to contact, its country and when
it was registered.

| | |
| --- | --- |
| Module | `core/tools/ips/ip_whois.py` |
| Parameter | `ip`: a public IP address, IPv4 or IPv6, such as `1.1.1.1` |
| Service | RDAP of each registry: ARIN, RIPE, APNIC, LACNIC and AFRINIC, without a key |
| Library | [whodap](https://github.com/pogzyb/whodap), with `network.client` |


## Results

The `name` of every result is the address that was looked up.

| Type | Value |
| --- | --- |
| `range` | The block the address is in: `1.1.1.0/24`, or `192.0.2.0 - 192.0.2.255` when the registry gives no prefix |
| `network` | The name the registry gives the block: `APNIC-LABS` |
| `holder` | The organization that registered it: `Google LLC` |
| `address`, `phone`, `email` | Those of the holder. An address goes in one line |
| `country` | Its code: `AU`. Not every registration has it |
| `registered` | A day: `2011-08-10` |
| `contact` | Someone else in the registration, one line each: `abuse: RIPE NCC Operations · abuse@ripe.net` |

Only organizations are holders. The people and teams in the registration are
contacts, with their role, name, phones, emails and address. RIPE also gives
its maintainers so, by their handle: `registrant: RIPE-NCC-MNT`. Faxes are not
kept.

The contacts can be the data of a person. They stay in the cache and in the
reports, and the model of the agent reads them: with a model that is not
local, they leave your machine.

An address that the registry does not have gives no results. Private and
reserved addresses are refused before asking anyone.


## How It Finds the Registry

Each block of addresses belongs to one of the five registries. The tool
reads the list of IANA, which says which one has the block, and asks it over
HTTPS. Both requests go through the client of `Network`.

[whois](../domains/whois.md) does the same for domains.


## Settings

In `[tools.ip_whois]` of `tools.toml`:

| Option | Default | Meaning |
| --- | --- | --- |
| `max_seconds` | 30 | The whole lookup: the list of IANA and the registry |


## Related Pages

- [Tools](../README.md)
- [whois](../domains/whois.md)
- [The ips Agent](../../ai/agents/ips.md)
