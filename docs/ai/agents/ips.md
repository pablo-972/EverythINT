# The ips Agent

Answers questions about a public IP address: who holds it and who to contact,
the block it is in, its country, when it was registered and its hostname.

| | |
| --- | --- |
| Target | A public IP address, IPv4 or IPv6, such as `1.1.1.1` or `2606:4700::1111`. Private and reserved ones, such as `192.168.1.1`, are refused: they have no holder to look up |
| Tools | [ip_whois](../../tools/ips/ip_whois.md), [reverse_dns](../../tools/ips/reverse_dns.md) |
| Model | `qwen3.5:2b` by default, in `[agents.ips]` of `ai.toml` |


## How It Works

Each tool finds all it knows of the address in one step: `ip_whois` who holds
it, and `reverse_dns` its hostname. The model runs the ones that the request
needs.

It starts from an address. The addresses of a domain are found by the
[domains](domains.md) agent: the planner can then give one of them to this
agent, in the next round. The other way round, a hostname found here is for
the domains agent: no tool of this one takes it.


## Requests It Fits

- "who holds 1.1.1.1"
- "which block is 8.8.8.8 in"
- "which company does 2606:4700::1111 belong to, and since when"
- "where to report abuse from 8.8.8.8"
- "the hostname of 8.8.8.8"


## Limits

- The holder is the organization that registered the block, often a hosting
  or internet provider, not who uses the address.
- The country is the one of the registration, not where the machine is.
- The hostname is written by whoever holds the address, and many have none.
- It does not know the domains on an address, its open ports or its
  reputation.


## Related Pages

- [Agents](README.md)
- [IP Tools](../../tools/ips/README.md)
- [The domains Agent](domains.md)
