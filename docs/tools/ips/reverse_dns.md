# reverse_dns

Finds the hostname of an IP address: the name its owner gave it in DNS. It
often tells what the machine is for and which domain it belongs to, such as
`mail.example.com`.

| | |
| --- | --- |
| Module | `core/tools/ips/reverse_dns.py` |
| Parameter | `ip`: a public IP address, IPv4 or IPv6, such as `1.1.1.1` |
| Service | Cloudflare DNS over HTTPS by default, without a key |
| Library | [dnspython](https://www.dnspython.org/), with `network.client` |


## Results

The `name` of every result is the address that was looked up.

| Type | Value |
| --- | --- |
| `hostname` | The name of the address, without its last dot: `one.one.one.one`. An address may have several |

An address without a hostname gives no results: many have none.


## How It Works

DNS keeps these names in records of type PTR, under the address written
backwards: `1.2.3.4` is asked as `4.3.2.1.in-addr.arpa`, and an IPv6 address
under `ip6.arpa`. dnspython builds that name, and the tool asks for its PTR in
one request.


## What the Hostname Says

- Whoever holds the address writes it, so it may be old or false. To check
  it, look up the `A` or `AAAA` of the hostname: it should give the same
  address.
- It is often a generic one of the provider, such as
  `ec2-192-0-2-1.compute-1.amazonaws.com`. That tells whose machine it is,
  but not who uses it.
- It is not the list of the domains on that address, which DNS cannot give.


## Settings

It uses those of `[tools.dns]` in `tools.toml`, `url` and `timeout_seconds`,
so the DNS server is chosen in one place: see [dns](../domains/dns.md#settings).
That server sees every address that is looked up.


## Related Pages

- [Tools](../README.md)
- [dns](../domains/dns.md)
- [The ips Agent](../../ai/agents/ips.md)
