# Configuration Problems

Errors when EvINT loads its settings.


## `error: missing config/defaults/ai.toml: restore it with git`

A file of `config/defaults/` was deleted or renamed. It has the defaults of
every option, so EvINT cannot start without it. Get it back from git:

```bash
git checkout -- config/defaults/
```


## `invalid TOML file: .../config/user/ai.toml: ...`

One of your files is not valid TOML. The error says which file, and the line
and column of the mistake.


## `unknown key "..."`

A key in a TOML file or an `EVINT_*` variable is not an option. The error
lists the valid keys of that section. Check the spelling, such as `max_steps`
and not `max_step`.


## `error: ai.toml has no [agents.<name>]`

The agent has no model in `config/defaults/ai.toml` nor in yours. Every agent
of EvINT has its section in the defaults; an agent of your own needs it in
`config/user/ai.toml`.


## Related Pages

- [Troubleshooting](README.md)
- [Configuration](../getting-started/configuration.md)
