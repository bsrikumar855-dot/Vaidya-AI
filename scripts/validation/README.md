# Validation scripts

| Script | Checks |
| --- | --- |
| `check_links.py` | Relative links and heading anchors in all Markdown files; external URLs are not fetched |
| `check_structure.py` | Every path named by the [master brief](../../docs/product/source/PHASE_0_MASTER_BRIEF.md) exists in Git, or is listed in `DEVIATIONS` with a reason |
| `generate_registry_docs.py --check` | Engine, agent and model documents match their YAML sources |
| `generate_backlog_docs.py --check` | Backlog and traceability documents match their YAML sources |

Run all of them with `make validate`.
