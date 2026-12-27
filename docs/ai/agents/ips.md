# The ips Agent

Answers questions about a public IP address: who holds it, the block it is
in, its country and when it was registered.

| | |
| --- | --- |
| Target | A public IP address, IPv4 or IPv6, such as `1.1.1.1` or `2606:4700::1111`. Private and reserved ones, such as `192.168.1.1`, are refused: they have no holder to look up |
| Tools | [ip_whois](../../tools/ips/ip_whois.md) |
| Model | `qwen3.5:2b` by default, in `[agents.ips]` of `ai.toml` |


## How It Works

It runs `ip_whois` on the address, which finds everything it knows in one
step, and answers from it.

It starts from an address. The addresses of a domain are found by the
[domains](domains.md) agent: the planner can then give one of them to this
agent, in the next round.


## Requests It Fits

- "who holds 1.1.1.1"
- "which block is 8.8.8.8 in"
- "which company does 2606:4700::1111 belong to, and since when"


## Limits

- The holder is the organization that registered the block, often a hosting
  or internet provider, not who uses the address.
- The country is the one of the registration, not where the machine is.
- It does not know the names, the open ports or the reputation of an
  address.


## Related Pages

- [Agents](README.md)
- [ip_whois](../../tools/ips/ip_whois.md)
- [The domains Agent](domains.md)
