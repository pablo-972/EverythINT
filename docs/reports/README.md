# Reports

Every search ends in a `Report` (`core/report/models.py`, built by
`build_report()` in `core/report/build.py`): the request, the
answer, what the planner decided, and what each agent found and did. The
formats only show it in different ways.

| Format | Option | File | For |
| --- | --- | --- | --- |
| Terminal | Always | | Reading the result at once |
| JSON | Always, and `-f json` | `search-<time>.json` | The whole record, with all that the tools returned, for scripts and other programs |
| CSV | `-f csv` | `search-<time>.csv` | What was found, for spreadsheets and other tools |
| STIX 2.1 | `-f stix` | `search-<time>.stix.json` | Threat intelligence platforms, such as OpenCTI or MISP |

Every search saves its JSON in `.evint/searches/`, the history of EvINT, and
the terminal ends with its path. It is saved when the search ends: one that
breaks before leaves only its logs. Nothing deletes the old ones, and the
folder can be deleted at any time.

The files of `-f` are the ones you choose to keep: they go to `reports/`, or
to the folder of `-o`. The time of every file is in UTC, and each search gets
a new one.


## Terminal

```text
Prompt
──────
the mail servers of example.com

Answer
──────
✓ example.com receives its mail in Outlook.

Planner
───────
Round   Agent     Target        Missing                       Evaluation
──────────────────────────────────────────────────────────────────────────
1       domains   example.com                                 ✓ achieved

Agents
──────
Domains
  Round 1 · example.com
    1 › dns  domains: example.com · types: A, MX                   2 results
        why      The mail servers are in the MX records.
        found    example.com
                 ├── a   93.184.215.14
                 └── mx  0 example-com.mail.protection.outlook.com
        saw      The MX points to Outlook.

    answer   The MX points to Outlook.

rounds: 1 · tools run: 1 · results: 2 · tokens: 1,840
full report: .evint/searches/search-20261206-205714.json
```

In each step, `found` is what the tool returned, a fact, and `saw` is what the
model says about it. Each type of a name shows at most five values; the files
have all of them.

What an agent remembered of its target is a step too, also what an earlier
search looked up for another question. It has `-` instead of a number, and when
it ran:

```text
    - › whois  domain: example.com                                 1 result
        ran      3 hours ago, remembered
        found    example.com
                 └── registrar  Example Registrar
```

It does not count in `tools run`. The JSON has it among the steps, with
`remembered_at`, which is `null` in those that ran.

The answer is the one of the agents, with a line per target if there are
several. An answer with `?` instead of `✓` is not checked: some of it is what a model
knows, and no tool found it. The JSON says it in `checked`, and the STIX report
at the start of its description.

The width is limited to 100 columns, and the colors are only used when the
output is a terminal.


## JSON

The whole report, with its own shape, so that it does not change when the
code of the agents changes:

```json
{
  "request": "the mail servers of example.com",
  "created_at": "2026-12-06T20:57:14Z",
  "answer": {"text": "...", "achieved": true, "missing": "", "checked": true},
  "planner": [
    {"round": 1, "tasks": [{"agent": "domains", "target": "example.com", "missing": ""}],
     "evaluation": {"achieved": true, "missing": ""}}
  ],
  "agents": {
    "domains": {
      "found": {"example.com": {"a": ["93.184.215.14"], "mx": ["0 example-com..."]}},
      "tasks": [
        {"round": 1, "target": "example.com", "missing": "",
         "steps": [{"tool": "dns", "remembered_at": null, "reason": "...",
                    "params": {...}, "results": 2, "error": null, "seen": "...", "leads": [],
                    "found": {"example.com": {"a": ["93.184.215.14"], "mx": ["0 example-com..."]}}}],
         "answer": "...", "checked": true, "stopped": null}
      ]
    }
  },
  "stats": {"rounds": 1, "tools_run": 1, "results": 2, "tokens": 1840}
}
```

| Part | Holds |
| --- | --- |
| `answer` | The answer to the request, what is missing, and whether it is checked |
| `planner` | Each round: the tasks it gave and its evaluation |
| `agents.<name>.found` | Every value found or remembered, by name and type, once |
| `agents.<name>.tasks` | Each task, step by step: tool, why, parameters, number of results, error, what the model saw, its leads, and in `found` all that the tool returned |
| `stats` | Rounds, tools run without the remembered ones, distinct results and tokens |


## CSV

What the agents found, one row per value:

```csv
agent,name,type,value
domains,example.com,a,93.184.215.14
domains,example.com,mx,0 example-com.mail.protection.outlook.com
```

The values come from services that others control, such as the TXT records
of a domain. A value that starts with `=`, `+`, `-`, `@`, a tab or a carriage
return gets a `'` in front, so that a spreadsheet does not run it as a
formula.


## STIX 2.1

A bundle with an `identity` for EvINT, a `report` with the request and the
answer, and one object for each thing found:

| Found | STIX |
| --- | --- |
| A domain, subdomain or server | `domain-name` |
| An IP address that was looked up | `ipv4-addr` or `ipv6-addr` |
| A web page | `url` |
| `a`, `aaaa` | `ipv4-addr`, `ipv6-addr`, in `resolves_to_refs` of the domain |
| `cname` | `domain-name`, in `resolves_to_refs` of the alias |
| `mx`, `ns`, `subdomain`, `related_domain`, `hostname` | A `relationship` `related-to`, with the type as its description |
| Anything else, such as `txt` or `holder` | A `note` about the domain, the address or the page |

The ids of domains and addresses come from their value, as the standard
asks, so the same domain has the same id in every report, and the tools that
import several reports join them. The identity of EvINT has a fixed id too.


## Related Pages

- [Command Line](../getting-started/cli.md)
- [Architecture](../architecture/README.md)
