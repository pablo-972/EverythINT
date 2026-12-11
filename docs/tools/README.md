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

`Network` (`core/tools/network.py`) is the only way out of the tools:
every request follows `[network]` (its `User-Agent`). A tool never creates
its own client nor uses the SDK of a service, which would have its own. So
when a proxy or Tor come, they apply to every tool at once. The tools that
use DNS do it over HTTPS, so all their traffic goes through it too.

`Network.get()` returns only good answers. A timeout, a failed connection or
an error code raises `NetworkError`, a `ToolError` with a reason short enough
for the model (`HTTP 503`, not the whole message of httpx) and its
`status_code`, so a tool can decide whether to try again.


## Tools

| Tool | Topic | Finds |
| --- | --- | --- |
| [crtsh](crtsh.md) | Domains | Subdomains, and other domains in the same certificates |
| [dns](dns.md) | Domains | A, AAAA, MX, NS and TXT records |


## Related Pages

- [Agents](../agents/README.md)
- [Architecture](../architecture/README.md#adding-a-tool)
- [Configuration](../getting-started/configuration.md#tools)
