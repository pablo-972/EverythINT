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
- Its docstring says what it does: the model reads it to choose the tool. The
  `Args:` section has a line for every parameter.
- Some parameters are given by the code, found by their type: a `Network`
  for a tool that goes out to the internet, and its class of settings
  (`CrtshSettings`) for one with a section in `tools.toml`. Both are
  optional, and the model never sees them.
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
(`domains/domain.py`): the type its tools take (`Domain`) and the `type` of
each `Item` they return (`DomainResult`).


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

`Network` (`core/tools/gateways/network.py`) is the only way out of the tools:
every request follows `[network]` (its `User-Agent`). A tool never creates
its own client. A library is used, rather than writing the requests by hand,
when it takes an HTTP client: it gets `network.client`, an `httpx2`
client, so its requests leave with the same settings. A library that cannot
take one, such as an SDK with a client of its own, is not used. So when a
proxy or Tor come, they apply to every tool at once. The tools that use DNS
do it over HTTPS, so all their traffic goes through it too.

Redirects are followed: some registries answer RDAP with one.


## Programs

A tool that runs a program, such as subfinder, runs it with `run_program()`
(`core/tools/gateways/program.py`): without a shell, with a list of
arguments, and stopped after `max_seconds` with the lines it wrote until
then. It looks for the program in `.evint/bin/`, where `setup/` puts it, and
then in the `PATH`, as in Docker. Each program has its home folder in
`.evint/tools/<name>/`, so what it writes stays there, and gets the
environment of EvINT without the `EVINT_*` variables.

`Network.get()` returns only good answers. A timeout, a failed connection or
an error code raises `NetworkError`, a `ToolError` with a reason short enough
for the model (`HTTP 503`, not the whole message of httpx2) and its
`status_code`, so a tool can decide whether to try again.


## The Cache and the Memory

Both are in `.evint/db/evint.db`, reached through SQLAlchemy
(`core/db/database.py`), so the database can move from SQLite to Postgres
by changing its URL. The tools know nothing of them: the agents run every
tool through `ToolRunner` (`core/tools/runner.py`), which looks in the cache
first, and gives the tool the network and its settings when it runs it.

- **The cache** (`ToolCache`, `core/db/cache.py`, table `cache`) keeps every
  run of a tool that did not fail, with its parameters and the time. Before
  running a tool, the agent looks there: the same tool with the same
  parameters, in any order, run less than `[cache] max_age_hours` ago
  (`evint.toml`, 24 by default) is not run again, also in a later search. A
  run with an error is not kept, so it is tried again the next time.
  `max_age_hours = 0` turns it off.
- **The memory** (`Memory`, `core/db/memory.py`, table `memory`) keeps what
  the model saw in each result: its answer, its leads, which model and for
  which request. They are its words, never facts, so each entry belongs to
  a result of the cache and is deleted when that result is replaced. A
  result has one entry each time a model looks at it. An agent starts with
  what both hold on its target (see [Agents](../agents/README.md)).


## Tools

| Tool | Topic | Finds |
| --- | --- | --- |
| [crtsh](crtsh.md) | Domains | Subdomains, and other domains in the same certificates |
| [subfinder](subfinder.md) | Domains | Subdomains, from many public sources at once |
| [dns](dns.md) | Domains | A, AAAA, MX, NS, TXT, SOA, CAA and DMARC records |
| [whois](whois.md) | Domains | Registrar, holder, dates and status of the registration |


## Related Pages

- [Agents](../agents/README.md)
- [Architecture](../architecture/README.md#adding-a-tool)
- [Configuration](../getting-started/configuration.md#tools)
