# Agents

An agent answers questions about one kind of target, with its own tools and
its own model. The planner chooses which ones a request needs.

All of them work in the same way, explained in [AI](../README.md): these
pages only say what is particular to each one.


## The Agents

```mermaid
flowchart LR
    Planner[Planner] --> domains[domains]
    Planner --> ips[ips]
    Planner --> dorks[dorks]
    domains --> crtsh[crtsh]
    domains --> subfinder[subfinder]
    domains --> dns[dns]
    domains --> whois[whois]
    ips --> ip_whois[ip_whois]
    ips --> reverse_dns[reverse_dns]
    dorks --> web_search[web_search]
```

| Agent | Target | Tools |
| --- | --- | --- |
| [domains](domains.md) | A domain or one of its names | [crt.sh, subfinder, DNS, whois](../../tools/domains/README.md) |
| [ips](ips.md) | A public IP address | [whois and reverse DNS of IP addresses](../../tools/ips/README.md) |
| [dorks](dorks.md) | Any text or site | [web search with dorks](../../tools/dorks/README.md) |


## What Makes an Agent

Each one is an `Agent` in `core/ai/agents/registry.py`:

| Field | Meaning |
| --- | --- |
| `name` | Also the name of its section in `ai.toml`, `[agents.<name>]` |
| `description` | What it finds and what its target is. The planner reads it to choose |
| `tools` | The ones its model may choose |
| `clean_target` | Says whether it can investigate a target, and cleans it |

To write a new one, see
[Adding an Agent](../../architecture/README.md#adding-an-agent).


## Related Pages

- [AI](../README.md)
- [Tools](../../tools/README.md)
- [Configuration](../../getting-started/configuration.md#models)
