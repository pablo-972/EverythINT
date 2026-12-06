# Tools

A tool talks to one service and returns what it found. It only reads: it
never changes anything on the other side. Tools are grouped by topic in
`core/tools/`, one module each.


## Writing a Tool

A tool is an async function with `@tool`, as in the OpenAI Agents SDK:

```python
@tool
async def crtsh(
    client: httpx.AsyncClient,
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
- The first two parameters are given by the code: the HTTP client and its
  section of `tools.toml`. The model never sees them.
- The types of the other parameters build the class that validates what the
  model writes. Limits go in `Annotated` with `Field`:
  `Annotated[list[Domain], Field(min_length=1, max_length=20)]`.
- It returns a list of `Item` and raises `ToolError` when its service fails,
  with the results it got before failing.

`@tool` checks all of this when EvINT starts: a missing docstring, a
parameter without its line in `Args:`, or a tool without its section in
`tools.toml` is an error at once.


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

Every tool uses one HTTP client, created with the settings of `[network]`
(its `User-Agent`). The tools that use DNS do it over HTTPS, so all their
traffic goes through that client.

The reason of an HTTP error is kept short for the model: `HTTP 503`, not the
whole message of httpx.


## Tools

| Tool | Topic | Finds |
| --- | --- | --- |
| [crtsh](crtsh.md) | Domains | Subdomains, and other domains in the same certificates |
| [dns](dns.md) | Domains | A, AAAA, MX, NS and TXT records |


## Related Pages

- [Agents](../agents/README.md)
- [Architecture](../architecture/README.md#adding-a-tool)
- [Configuration](../getting-started/configuration.md#tools)
