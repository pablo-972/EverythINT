# whois

Looks up the registration of a domain: its registrar, its holder and how to
reach it, when it was registered and when it expires, its name servers and its
status.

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
| `address`, `phone`, `email` | Those of the holder, when the registry shows them. An address goes in one line |
| `registered`, `expires` | A day: `1997-09-15` |
| `ns` | A name server, as in [dns](dns.md) |
| `registry_status` | A lock or state: `client transfer prohibited` |
| `status` | `not registered`, when the registry does not have it |

Most registries hide the holder of a domain, and more so if it is a person:
then these values are missing, or say `REDACTED FOR PRIVACY`. When they are
there they can be the data of a person. They stay in the cache and in the
reports, and the model of the agent reads them: with a model that is not
local, they leave your machine.

The administrative, technical and billing contacts are not kept.


## RDAP and Whois

RDAP is the JSON successor of whois, over HTTPS, so it goes through the
client of `Network`. Some registries have no RDAP, such as the ones of `.io`
and `.eu`: for them the tool asks whois, over port 43, with the proxy of
`Network` when there is one. The library reads both answers into the same
fields.

The registry of `.es` has no RDAP and only answers whois to the addresses it
has authorized. It is in `closed_registries`, so the tool does not ask it and
fails at once. To look up a `.es` domain:

- By hand, in [dominios.es](https://www.dominios.es).
- With EvINT, asking Red.es to authorize your address, which must be a fixed
  one: "Solicitud de acceso a servicio de whois por el puerto 43", in
  [sede.red.gob.es](https://sede.red.gob.es). Then write
  `closed_registries = []` in `[tools.whois]` of `config/user/tools.toml`.

The library uses the list of suffixes it ships with, so it downloads nothing
and writes nothing outside the project.


## Settings

In `[tools.whois]` of `tools.toml`:

| Option | Default | Meaning |
| --- | --- | --- |
| `timeout_seconds` | 15 | Per request of whois. RDAP only has `max_seconds` |
| `max_seconds` | 45 | The whole lookup: the list of servers, the registry and the registrar |
| `closed_registries` | `["es"]` | Registries that are not asked, since they only answer to authorized addresses |


## Related Pages

- [Tools](../README.md)
- [dns](dns.md)
- [The domains Agent](../../ai/agents/domains.md)
