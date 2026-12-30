# Dork Tools

The tools that search the web with dorks, in `core/tools/dorks/`. The
[dorks](../../ai/agents/dorks.md) agent uses them. There is one:

| Tool | Finds | Service |
| --- | --- | --- |
| web_search | The pages and files that follow a dork: address, title and a piece of their text | Google, in a window of Chromium |

`web_search.py` is the tool. `filters.py` has the types of its parameters, such
as `Sites` or `Filetypes`, and `dork.py` writes the dork with them. `google.py`
searches it and reads the page, and has `WebResult`, the types of the results.


## Parameters

The model fills them, and the code writes the dork. All of them go
together: a page must follow every filter.

| Parameter | Writes |
| --- | --- |
| `words` | The words as they are |
| `phrases` | `"Jane Doe"` |
| `sites` | `site:github.com`, or `site:a.com OR site:b.com`. Also the end of a domain, `edu`, or a folder, `github.com/torvalds` |
| `filetypes` | `filetype:pdf`, or `filetype:pdf OR filetype:xlsx` |
| `in_title`, `in_url`, `in_text` | `intitle:`, `inurl:`, `intext:` |
| `exclude_words`, `exclude_sites` | `-word`, `-site:a.com` |
| `after`, `before` | `after:2024`, `before:2024-01-31` |

The log has each dork as it was sent.


## Results

The `name` of every result is the address of the page.

| Type | Value |
| --- | --- |
| `title` | Its title |
| `snippet` | The piece of its text that Google shows |

Google hides the address of each result behind a link of its own. The tool asks
that link where it goes, one by one, `link_seconds` apart. It does not open the
page, so its site does not see you. After about five, Google checks who is
asking. The tool stops there, and the name of the rest is the address as Google
shows it, cut: `https://github.com > torvalds > lin...`.

When no page has a phrase exactly so, Google may show pages without the quotes,
and the tool cannot tell them apart.

A search without results gives none. A page that cannot be read, because Google
changed it, is an error: it is never taken for a search without results.


## The Captcha

Google often asks for a captcha in the first search, and then not for a while.

```mermaid
flowchart LR
    Open[Open the search] --> Check{Captcha or cookies?}
    Check -->|no| Read[Read the results]
    Check -->|yes| Front[Bring the window to the front]
    Front --> Wait{Solved in captcha_seconds?}
    Wait -->|yes| Read
    Wait -->|no| Error[Error of the step]
```

The code never tries to solve it or to get past it, nor hides that a program
drives the browser: it waits for you. Google does not want automated searches,
also with a person at the captcha, so keep them few.


## The Browser

`Browser` (`core/tools/gateways/browser.py`) opens Chromium with
[Playwright](https://playwright.dev/python/), with the first page, and closes it
at the end of the search. If you close the window, the next page opens another.

- **Chromium** is in `.evint/browsers/`, where `setup/` puts it. It is not the
  browser you use. Its version is the one of the Playwright installed.
- **Its profile**, with its cookies, is in `.evint/tools/chromium/`, so that a
  captcha you solved also counts for the next searches. Delete that folder to
  start again. Two searches cannot use it at the same time.
- **It does not go through `Network`**: it has its own `User-Agent` and its own
  connections.


## Settings

In `[tools.web_search]` of `tools.toml`:

| Option | Default | Meaning |
| --- | --- | --- |
| `timeout_seconds` | 30 | Per page of results, without the time of a captcha |
| `captcha_seconds` | 120 | For you to solve a captcha |
| `wait_seconds` | 8 | Between one search and the next |
| `link_seconds` | 1.5 | Before each link of a page. With less, Google gives fewer addresses |


## Related Pages

- [Tools](../README.md)
- [The dorks Agent](../../ai/agents/dorks.md)
- [Problems with the dork tools](../../troubleshooting/tools.md#dorks)
