# Tools

A tool talks to one service and returns what it found. It only reads: it
never changes anything on the other side. Tools are grouped by topic in
`core/tools/`, one module each.


## Writing a Tool

A tool is an async function with `@tool`, as in the OpenAI Agents SDK:

```python
@tool
async def crtsh(
    network: Network,
    settings: CrtshSettings,
    domain: Domain,
) -> list[Item]:
    """Finds the subdomains of a domain, such as www or mail, and other
    domains in its certificates.

    Args:
        domain: The domain, such as example.com.
    """
```

- Its name is the name of the tool.
- Its docstring says what it does: the model reads it to choose the tool. It
  only speaks of its own tool, never of another one. The `Args:` section has
  a line for every parameter.
- Some parameters are given by the code, found by their type: a `Network`
  for a tool that goes out to the internet, a `Browser` for one that needs a
  real page, and its class of settings
  (`CrtshSettings`) for one with a section in `tools.toml`. Two tools may
  share a section, as `dns` and `reverse_dns` do. All are optional, and the
  model never sees them.
- The types of the other parameters build the class that validates what the
  model writes, with the text of `Args:` as the description of each one.
  Its JSON schema is what the model follows. Limits go in `Annotated` with
  `Field`: `Annotated[list[Domain], Field(min_length=1, max_length=20)]`.
- It returns a list of `Item` and raises `ToolError` when its service fails,
  with the results it got before failing.

`@tool` checks all of this when EvINT starts: a missing docstring or a
parameter without its line in `Args:` is an error at once.

A tool that runs a program, such as subfinder, says which one with
`@tool(program="subfinder")`. When the program is not installed, the search
leaves the tool out of its agents, with a warning in the log, so that the
model does not spend steps on it.

Each topic has, next to its tools, a module named after what it looks into
(`domains/domain.py`, `ips/address.py`): the types its tools take (`Domain`,
`IpAddress`) and the `type` of each `Item` they return (`DomainResult`,
`IpResult`). In `dorks/` they are apart: the types of the filters in
`filters.py`, and `WebResult` in `google.py`.


## What a Tool Returns

Every tool returns a `ToolResult`, also when it fails:

| Field | Meaning |
| --- | --- |
| `tool` | Its name |
| `params` | The parameters the model filled, validated |
| `results` | A list of `Item`: `name`, `type` and `value` |
| `error` | Why it failed, or `null` |

An `Item` says what is known of a name, such as
`mail.example.com`, `a`, `192.0.2.1`. A failure never stops the agent: a
`ToolError`, or any other exception of a tool, becomes the `error` of the
step, and the model sees it.


## The Network

`Network` (`core/tools/gateways/network.py`) is the way out of the tools,
except for programs and [the browser](dorks/README.md#the-browser): every request
follows `[network]` (its `User-Agent`). A tool never creates
its own client. A library is used, rather than writing the requests by hand,
when it takes an HTTP client: it gets `network.client`, an `httpx2`
client, so its requests leave with the same settings. A library that cannot
take one, such as an SDK with a client of its own, is not used. So when a
proxy or Tor come, they apply to every tool at once. The tools that use DNS
do it over HTTPS, with `ask_dns()` (`core/tools/gateways/resolver.py`), so all
their traffic goes through it too.

Redirects are followed: some registries answer RDAP with one.

`Network.get()` returns only good answers. A timeout, a failed connection or
an error code raises `NetworkError`, a `ToolError` with a reason short enough
for the model (`HTTP 503`, not the whole message of httpx2) and its
`status_code`, so a tool can decide whether to try again.


## Programs

A tool that runs a program, such as subfinder, runs it with `run_program()`
(`core/tools/gateways/program.py`): without a shell, with a list of
arguments, and stopped after `max_seconds` with the lines it wrote until
then. It looks for the program in `.evint/bin/`, where `setup/` puts it, and
then in the `PATH`, as in Docker. Each program has its home folder in
`.evint/tools/<name>/`, so what it writes stays there, and gets the
environment of EvINT without the `EVINT_*` variables.


## The Cache

The tools know nothing of it: the agents run every tool through `ToolRunner`
(`core/tools/runner.py`), which looks in the cache first, and gives the tool
the network and its settings when it runs it.

```mermaid
flowchart LR
    Agent[Agent] --> Runner[ToolRunner]
    Runner --> Cache{In the cache?}
    Cache -->|yes| Result[ToolResult]
    Cache -->|no| Tool[Run the tool]
    Tool --> Result
    Tool -->|if it did not fail| Keep[(Cache)]
```

`ToolCache` (`core/db/cache.py`) keeps every run of a tool that did not fail,
with its parameters and the time. The same tool with the same parameters, in
any order, run less than `[cache] max_age_hours` ago (`evint.toml`, 24 by
default) is not run again, also in a later search. A run with an error is not
kept, so it is tried again the next time. `max_age_hours = 0` turns it off.

It is in `.evint/db/evint.db`, reached through SQLAlchemy
(`core/db/database.py`), so the database can move from SQLite to Postgres by
changing its URL. What the models saw in each result is kept next to it: see
[Memory](../ai/loop/memory.md).


## Tools

| Topic | Tools | Agent |
| --- | --- | --- |
| [Domains](domains/README.md) | [crtsh](domains/crtsh.md), [subfinder](domains/subfinder.md), [dns](domains/dns.md), [whois](domains/whois.md) | [domains](../ai/agents/domains.md) |
| [IPs](ips/README.md) | [ip_whois](ips/ip_whois.md), [reverse_dns](ips/reverse_dns.md) | [ips](../ai/agents/ips.md) |
| [Dorks](dorks/README.md) | [web_search](dorks/README.md) | [dorks](../ai/agents/dorks.md) |


## Related Pages

- [Agents](../ai/agents/README.md)
- [Architecture](../architecture/README.md#adding-a-tool)
- [Configuration](../getting-started/configuration.md#tools)
