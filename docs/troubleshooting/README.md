# Troubleshooting

Known issues and their fixes, grouped by where they happen.

| Page | Look here when |
| --- | --- |
| [AI](ai.md) | The agent searches too little, Ollama does not answer, or an answer is wrong, cut or not valid |
| [Tools](tools.md) | crt.sh, subfinder, whois or DNS fail, find too little, an IP address is refused, or Google asks for captchas |
| [Configuration](configuration.md) | EvINT stops before searching, with an error about a file, a key or a section |

With a small model, how you write the request matters: "busca la IP de..."
works better than "dime la IP de...". See
[Prompt Engineering](ai.md#prompt-engineering).

The logs say what each agent did and why: see
[Logs](../getting-started/cli.md#logs).


## Related Pages

- [Configuration](../getting-started/configuration.md)
- [Command Line](../getting-started/cli.md)
