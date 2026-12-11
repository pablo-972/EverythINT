# dns

Looks up DNS records over HTTPS: IP addresses, mail servers, name servers and
the texts that show the services a domain uses.

| | |
| --- | --- |
| Module | `core/tools/domains/dns.py` |
| Parameters | `domains`: one or more names. `types`: `A`, `AAAA`, `MX`, `NS`, `TXT` |
| Service | Cloudflare DNS over HTTPS by default, without a key |


## Results

| Type | Value |
| --- | --- |
| `a`, `aaaa` | An IPv4 or IPv6 address |
| `mx` | Priority and mail server: `0 example-com.mail.protection.outlook.com` |
| `ns` | A name server |
| `txt` | The whole text, its pieces joined |
| `cname` | The real name, when the name is an alias |
| `status` | `does not exist`, when the name has no DNS |

The values are cleaned for the model: names without their last dot, TXT
without quotes, and an MX of `.` written as `no mail server: it takes no
mail`.

Each name and type is one lookup, and they run at the same time, up to
`max_concurrent`. If some fail and others work, the results are kept and the
error lists the ones that failed.


## Settings

In `[tools.dns]` of `tools.toml`:

| Option | Default | Meaning |
| --- | --- | --- |
| `url` | `https://cloudflare-dns.com/dns-query` | Any server with the JSON API of Cloudflare or Google |
| `timeout_seconds` | 15 | Per request |
| `max_concurrent` | 10 | Lookups at the same time |


## Why Over HTTPS

Plain DNS uses UDP, which Tor cannot carry, and would leave the network as it
is. Over HTTPS it goes through the same client as every other tool. The cost
is that the DNS server sees every name that is looked up.


## Related Pages

- [Tools](README.md)
- [crtsh](crtsh.md)
- [The domains Agent](../agents/domains.md)
