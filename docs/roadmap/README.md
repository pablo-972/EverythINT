# Roadmap

What EvINT does today, and what comes next. The order of the next steps may
change.


## Done

- A planner that splits a request into tasks, evaluates the result, and plans
  again what is missing.
- One loop for every agent: choose a tool, fill its parameters, run it,
  follow the leads.
- The `domains` agent, with crt.sh and DNS over HTTPS.
- Answers of the models validated against a JSON schema, with retries.
- Reports in the terminal, JSON, CSV and STIX 2.1.
- Configuration in TOML files, validated when loaded.


## Next

- **Less copying for the models.** The model chooses which names to follow,
  and the code fills the lists of names, so that an agent can look up dozens
  of subdomains.
- **No repeated work.** The tools already run in a search are shared between
  its tasks, and the planner cannot repeat a task it already ran.
- **A benchmark.** Scenarios with saved answers of the services, to measure
  each model and prompt with numbers.
- **More agents.** People and usernames, social networks, breaches and the
  web, each with free sources.
- **A graph.** What every search finds, stored in Neo4j and linked, so that
  agents can start from what others found.
- **Reports written by a model**, from the facts of the JSON report.
- **A web interface** on top of the same core.


## Related Pages

- [Architecture](../architecture/README.md)
- [Development](../development/README.md)
