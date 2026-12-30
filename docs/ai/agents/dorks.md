# The dorks Agent

Searches the web with dorks: the operators of a search engine, such as `site:`,
`filetype:` or `intext:`. It finds the pages that mention a user name, a person,
an email, an IP address or any text, and the documents and pages published in a
site.

| | |
| --- | --- |
| Target | Any text or site, such as a user name, `203.0.113.7` or `example.com` |
| Tools | [web_search](../../tools/dorks/README.md) |
| Model | `qwen3.5:2b` by default, in `[agents.dorks]` of `ai.toml`, with a bigger `num_ctx` than the others: the texts of the pages are long |


## How It Works

The model fills the filters it needs, such as the site and the type of file, and
the code writes the dork. The results are kept, as those of any tool, in the
cache and in the report of the search.

It searches Google in a window of Chromium. When Google asks for a captcha, you
solve it in that window, and the search goes on: see
[The Captcha](../../tools/dorks/README.md#the-captcha).


## Requests It Fits

- "busca el usuario torvalds en github"
- "busca documentos pdf de who.int sobre malaria"
- "busca paginas que mencionen la IP 1.1.1.1"
- "busca paginas de login en python.org"


## Limits

- Someone has to be there: a captcha that nobody solves is the error of the
  step. It is not for searches that run alone.
- It is left out without Chromium or without a screen, as in Docker. The log
  says why.
- It only sees the first page of results, about ten, and only what Google shows
  of each one: it does not open them yet. So it has nothing to follow, and its
  `max_leads` is 0.
- Only about the first five results of a search have their whole address: see
  [Results](../../tools/dorks/README.md#results).
- It searches at most `max_steps` times per task, 3 by default: too many
  searches end in captchas.
- The planner may take a request about an IP address for one of the
  [ips](ips.md) agent. Asking for the "paginas que mencionen" it helps.


## Related Pages

- [Agents](README.md)
- [Dork Tools](../../tools/dorks/README.md)
- [Problems with the dork tools](../../troubleshooting/tools.md#dorks)
