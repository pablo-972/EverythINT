# crtsh

Finds the subdomains of a domain in [crt.sh](https://crt.sh), the public
record of TLS certificates.

| | |
| --- | --- |
| Module | `core/tools/domains/crtsh.py` |
| Parameter | `domain`: the domain, such as `example.com` |
| Service | `https://crt.sh/`, without a key |


## Results

| Type | Value |
| --- | --- |
| `subdomain` | A name under the domain, such as `mail.example.com` |
| `related_domain` | A name of another domain in the same certificates, often of the same owner |

The `name` of every result is the domain that was searched. Wildcards lose
their `*.`, and emails and free text in the certificates are left out.

A certificate with names of more than `max_related_names` other domains is
shared, as some CDNs do, and its names are not related.


## Settings

In `[tools.crtsh]` of `tools.toml`:

| Option | Default | Meaning |
| --- | --- | --- |
| `url` | `https://crt.sh/` | The service |
| `timeout_seconds` | 60 | Per request |
| `max_seconds` | 120 | The whole search, with its tries |
| `tries` | 5 | Requests before giving up |
| `wait_seconds` | 5 | Between tries |
| `max_related_names` | 5 | Other domains a certificate may have to be related |


## Known Behavior

crt.sh is free and very loaded:

- An answer can take from one second to more than thirty.
- It often answers `502` or `503` for a few seconds, and sometimes `404` for
  domains it has. These, `429`, timeouts and pages that are not JSON are
  tried again.
- The same query may give a few names more or less from one time to the next.
  A name missing from an answer does not mean it is gone.


## Related Pages

- [Tools](../README.md)
- [dns](dns.md)
- [The domains Agent](../../ai/agents/domains.md)
