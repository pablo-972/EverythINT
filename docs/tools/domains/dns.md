# dns

Looks up DNS records over HTTPS: IP addresses, mail servers, name servers,
the texts that show the services a domain uses, and how it guards its mail
and its certificates.

| | |
| --- | --- |
| Module | `core/tools/domains/dns.py` |
| Parameters | `domains`: one or more names. `types`: `A`, `AAAA`, `MX`, `NS`, `TXT`, `SOA`, `CAA`, `DMARC` |
| Service | Cloudflare DNS over HTTPS by default, without a key |
| Library | [dnspython](https://www.dnspython.org/), with `network.client` |


## Results

| Type | Value |
| --- | --- |
| `a`, `aaaa` | An IPv4 or IPv6 address |
| `mx` | Priority and mail server: `0 example-com.mail.protection.outlook.com` |
| `ns` | A name server |
| `txt` | The whole text, its pieces joined |
| `soa` | The main DNS server and its contact: `primary ns1.example.com, contact admin@example.com` |
| `caa` | Who may issue its certificates: `issue letsencrypt.org` |
| `dmarc` | Its policy against forged mail, or `no DMARC policy` |
| `cname` | The real name, when the name is an alias |
| `status` | `does not exist`, when the name has no DNS |

dnspython reads each record into its fields, and the tool writes them as one
line for the model: names without their last dot, a TXT in one piece, and an
MX of `.` written as `no mail server: it takes no mail`.

`DMARC` is not a type of DNS: the tool asks for the TXT of `_dmarc.<name>`
and gives it in the name itself, so the model only picks the type. A
`_dmarc` that does not exist means that there is no policy, not that the
name does not exist.

Each name and type is one lookup, and they run at the same time, up to
`max_concurrent`. If some fail and others work, the results are kept and the
error lists the ones that failed.


## Settings

In `[tools.dns]` of `tools.toml`. [reverse_dns](../ips/reverse_dns.md) uses
the same server and timeout:

| Option | Default | Meaning |
| --- | --- | --- |
| `url` | `https://cloudflare-dns.com/dns-query` | Any server of DNS over HTTPS (RFC 8484), such as `https://dns.google/dns-query` |
| `timeout_seconds` | 15 | Per request |
| `max_concurrent` | 10 | Lookups at the same time |


## Why Over HTTPS

Plain DNS uses UDP, which Tor cannot carry, and would leave the network as it
is. Over HTTPS, dnspython sends it with the client of `Network`, the same as
every other tool. The cost is that the DNS server sees every name that is
looked up.


## Related Pages

- [Tools](../README.md)
- [crtsh](crtsh.md)
- [The domains Agent](../../ai/agents/domains.md)
