# subfinder

Finds the subdomains of a domain in many public sources at once, with
[subfinder](https://github.com/projectdiscovery/subfinder) of
ProjectDiscovery: archives of the web, records of DNS and of certificates,
crt.sh among them. It finds more names than [crtsh](crtsh.md), and works when
crt.sh fails.

| | |
| --- | --- |
| Module | `core/tools/domains/subfinder.py` |
| Program | `subfinder` 2.17.0, installed by `setup/` and in the Docker image |
| Services | Its sources that need no key |


## Parameters

The model fills them all, from what it read in the docstring:

| Parameter | Flag | Meaning |
| --- | --- | --- |
| `domain` | `-d` | The domain, such as `example.com`, or a subdomain to look under, such as `dev.example.com` |
| `all_sources` | `-all` | Also the slow sources: more names, but it can take minutes |
| `recursive` | `-recursive` | Only the sources that also find names under a subdomain, such as `a.dev.example.com` |
| `exclude_sources` | `-es` | Sources not to ask, such as `crtsh` when crtsh already ran or failed |
| `words` | | Keep only the names with one of these words, such as `mail`, `vpn` or `dev` |

`domain` must be the target or one of its subdomains, as in every tool.
`exclude_sources` takes only the sources that work without a key: `anubis`,
`commoncrawl`, `crtname`, `crtsh`, `digitorus`, `hackertarget`, `hudsonrock`,
`rapiddns`, `reconeer`, `scanmalware`, `shodanct`, `sitedossier`,
`subdomaincenter`, `submd`, `thc`, `threatcrowd` and `waybackarchive`. The
others need a key, and subfinder skips them while they have none.

`words` is not a flag: the code keeps the names whose part before the domain
has one of the words, so `mail` does not keep every name of `mailchimp.com`.
subfinder's own `-m` also takes the path of a file, which the model must not
write.

The code always adds `-oJ -silent -nc -duc`, so that the output is JSON it
can read and subfinder does not look for updates, and `-timeout` from the
settings. Every value goes after `=` (`-d=example.com`), so that one starting
with `-` is never taken for another flag.


## Results

| Type | Value |
| --- | --- |
| `subdomain` | A name under the domain, such as `mail.example.com` |

The same type as crtsh, so the model reads the results of both alike. The
`name` of every result is the domain that was searched. Wildcards lose their
`*.`, names of other domains are left out, and no name is repeated.

When the search takes more than `max_seconds`, subfinder is stopped: the
names it found until then are the results, with the error
`stopped after 180 seconds`. When it ends with an error, the error is its
last line on stderr.


## Settings

In `[tools.subfinder]` of `tools.toml`:

| Option | Default | Meaning |
| --- | --- | --- |
| `timeout_seconds` | 30 | Per source, in whole seconds (`-timeout`) |
| `max_seconds` | 180 | The whole search. What it found until then is kept |


## The Program

subfinder is a program in Go, run without a shell by `run_program()`
(`core/tools/gateways/program.py`). Go is not needed: its releases are
already built.

- **On this machine**, `setup/install.sh` and `setup/install.ps1` download
  the release, check it against the checksums of the release and put it in
  `.evint/bin/`. EvINT also finds it in the `PATH`. See
  [Installation](../getting-started/installation.md#subfinder).
- **In Docker**, `Dockerfile.evint` copies it from the official image,
  `projectdiscovery/subfinder`, to `/usr/local/bin/`. It is static, so it
  runs on the image of EvINT too.
- **Its files**: subfinder writes `config.yaml` and `provider-config.yaml`,
  even with `-version`. They go in `.evint/tools/subfinder/`, which is also
  its home folder, so nothing goes to yours: it adds its name to the config
  folder of the system, set to `.evint/tools/` (`XDG_CONFIG_HOME`, and
  `APPDATA` on Windows). In Docker that folder is in the volume of
  `.evint/`.
- **Its environment** is the one of EvINT without the `EVINT_*` variables,
  which may hold keys.
- **Without it**, the agents go on without this tool: `@tool(program=...)`
  says which program it needs, and the search leaves it out, with a warning
  in the log, when it is not installed.

To change its version, change it in the three places that name it:
`setup/install.sh`, `setup/install.ps1` and `deploy/Dockerfile.evint`.


## Known Behavior

- It does not go through `Network`: it is a program of its own. When Tor
  comes, it gets it with `-proxy`.
- Its sources overlap: crt.sh is one of them, so when crt.sh is down, the
  others still answer.
- `all_sources` adds sources that can take minutes, and `max_seconds` may
  cut them.


## Related Pages

- [Tools](README.md)
- [crtsh](crtsh.md)
- [dns](dns.md)
- [The domains Agent](../agents/domains.md)
