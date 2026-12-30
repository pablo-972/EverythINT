# Tool Problems

A tool that fails does not stop the search: its error is in its step, and the
agent goes on.


## Any Tool

### `the answer is not the expected JSON`

The service answered an error page. A failure is not kept in the cache, so
the next search asks again.


## Domains

### crt.sh answers `502`, `503` or nothing

crt.sh is often overloaded. The tool tries `tries` times, `wait_seconds`
apart, within `max_seconds`. If it still fails, try again later: the agent
goes on with DNS meanwhile.

### `subfinder is not installed`

The log says it when a search starts, and the agents go on without
subfinder. Run `bash setup/install.sh` (or `setup\install.ps1` on Windows),
which puts it in `.evint/bin/`, or install it by hand: see
[Installation](../getting-started/installation.md#subfinder). In Docker it is
in the image.

### `the registry of .es only answers whois to authorized addresses`

EvINT cannot find who registered a `.es` domain, unless Red.es authorizes your
address. See [whois](../tools/domains/whois.md#rdap-and-whois) for how to ask
for it, or look the domain up by hand in
[dominios.es](https://www.dominios.es).

### Few subdomains are looked up in DNS

An agent follows at most `max_leads` names per step. Raise it in
`[agents.<name>]` of `ai.toml`.


## IPs

### `not a public IP address: 192.168.1.1`

The search stops with `invalid answer from ...` and this reason. Private and
reserved addresses, such as `192.168.1.1` or `127.0.0.1`, have no holder to
look up, so no agent takes them. Ask about a public one.

### The holder is not the company that uses the address

The holder is the organization that registered the block, often a hosting or
internet provider. Who uses each address is not in the registration.

### There is no country

Not every registry gives it: for `8.8.8.8`, ARIN gives none. When there is
one, it is the country of the registration, not where the machine is.

### There is no hostname

Many addresses have none: only whoever holds the address can give it one. When
it is a generic one, such as `ec2-192-0-2-1.compute-1.amazonaws.com`, it is the
name of the provider for that machine.

### `no answer in 30 seconds`

The registry, or the list of IANA, took more than `max_seconds`. Try again
later, or raise it in `[tools.ip_whois]` of `config/user/tools.toml`.


## Dorks

### `dorks goes without web_search`

The log says why, and the search goes on without the `dorks` agent:

- `Chromium is not installed`: run `bash setup/install.sh` (or
  `setup\install.ps1` on Windows). See
  [Installation](../getting-started/installation.md#chromium).
- `there is no screen for the window of Chromium`: in Docker, or through SSH.
  Run it on your machine.

### `nobody solved the captcha in 120 seconds`

Google asked for a captcha and the window of Chromium was not answered. Search
again and solve it, or raise `captcha_seconds` in `[tools.web_search]` of
`config/user/tools.toml`.

### Google asks for a captcha too often

Raise `wait_seconds` in `[tools.web_search]`, or lower `max_steps` in
`[agents.dorks]`. A VPN also makes them more frequent.

### `the page of results is not the expected one`

Google changed its page, and the tool cannot read it. The selectors are in
`READ_RESULTS`, in `core/tools/dorks/google.py`.

### `browser: ... error while loading shared libraries`

Chromium needs libraries of the system that are missing. On Linux:

```bash
sudo .venv/bin/python -m playwright install-deps chromium
```


## Related Pages

- [Troubleshooting](README.md)
- [Tools](../tools/README.md)
