# Scripts

`dev.py` is the entry point for every developer command. The [Makefile](../Makefile) only calls it, so Windows users can run `python scripts/dev.py <command>` directly. It needs Python 3, uv, Node 22 with npm, and Docker for the stack commands.

| Command | Effect |
| --- | --- |
| `setup` | Creates `.env` with random local secrets, installs locked Python and JavaScript dependencies |
| `dev [--profile identity] [--profile inference] [--host-ports]` | Builds and starts the stack, waits until healthy |
| `down` | Stops the stack; named volumes are kept |
| `migrate`, `build` | Applies migrations; builds images |
| `health` | Queries liveness, readiness and capabilities; fails unless all return 200 |
| `lint`, `format`, `typecheck`, `test`, `test-contracts` | Code checks |
| `contracts`, `generate` | Regenerates contracts, or contracts and generated documents |
| `validate` | Checks generated files, links, required structure, secrets and compose configuration |

With Make, pass options through `ARGS`: `make dev ARGS="--profile inference"`.

| Directory | Contents |
| --- | --- |
| `validation/` | `check_links.py`, `check_structure.py` and the document generators |
| `setup/`, `development/`, `deployment/` | Reserved; nothing is needed there yet |
