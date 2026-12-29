# Contributing

1. Read [AGENTS.md](AGENTS.md). It applies to people as well as coding assistants.
2. Run `make setup` (or `python scripts/dev.py setup`). You need Python 3.11 with `uv`, Node 22 or later, and Docker for the full stack.
3. Take a task from [MASTER_BACKLOG.md](docs/development/MASTER_BACKLOG.md) whose dependencies are `WORKING`, in a path your division owns.
4. Branch and commit as described in [GIT_WORKFLOW.md](docs/development/GIT_WORKFLOW.md).
5. Meet the [Definition of Done](docs/development/DEFINITION_OF_DONE.md), run `make validate` and open a pull request using the template.

## Data and content

Never submit real patient data, even in a screenshot or a bug report. Do not copy code from other medical AI projects. State the source and licence of any dataset, model, terminology or document you propose; unverified means it stays out.

## Licence

The repository has no licence yet, so outside contributions cannot be accepted on clear terms. See [BLOCKERS.md](docs/development/BLOCKERS.md) (B-02).

## Security

Do not open a public issue for a vulnerability. Follow [SECURITY.md](SECURITY.md).
