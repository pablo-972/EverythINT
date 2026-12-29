# Reports

Every search ends in a `Report` (`core/report/models.py`, built by
`build_report()` in `core/report/build.py`): the request, the
answer, what the planner decided, and what each agent found and did. The
formats only show it in different ways.

| Format | Option | File | For |
| --- | --- | --- | --- |
| Terminal | Always | | Reading the result at once |
| JSON | `-f json` | `search-<time>.json` | The whole record, for scripts and other programs |
| CSV | `-f csv` | `search-<time>.csv` | What was found, for spreadsheets and other tools |
| STIX 2.1 | `-f stix` | `search-<time>.stix.json` | Threat intelligence platforms, such as OpenCTI or MISP |

The files go to `reports/`, or to the folder of `-o`. Their time is in UTC,
and each search gets a new file.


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
  Found
  example.com
  ├── a      93.184.215.14
  └── mx     0 example-com.mail.protection.outlook.com

  Tasks
  Round 1 · example.com
    1 › dns  domains: example.com · types: A, MX                   2 results
        why      The mail servers are in the MX records.
        saw      The MX points to Outlook.
    answer   The MX points to Outlook.

rounds: 1 · tools run: 1 · results: 2 · tokens: 1,840
```

Each type of a name shows at most five values; the files have all of them.

What an agent remembered of its target is in `Found` too, also what an earlier
search looked up for another question. In the tasks it has `-` instead of a
number, and when it ran:

```text
    - › whois  domain: example.com                                 5 results
        ran      3 hours ago, remembered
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
                    "params": {...}, "results": 2, "error": null, "seen": "...", "leads": []}],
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
| `agents.<name>.tasks` | Each task, step by step: tool, why, parameters, results, error, what the model saw and its leads |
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
| `a`, `aaaa` | `ipv4-addr`, `ipv6-addr`, in `resolves_to_refs` of the domain |
| `cname` | `domain-name`, in `resolves_to_refs` of the alias |
| `mx`, `ns`, `subdomain`, `related_domain`, `hostname` | A `relationship` `related-to`, with the type as its description |
| Anything else, such as `txt` or `holder` | A `note` about the domain or the address |

The ids of domains and addresses come from their value, as the standard
asks, so the same domain has the same id in every report, and the tools that
import several reports join them. The identity of EvINT has a fixed id too.


## Related Pages

- [Command Line](../getting-started/cli.md)
- [Architecture](../architecture/README.md)
