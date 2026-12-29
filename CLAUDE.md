@AGENTS.md

# Claude-specific notes

- Your default role is the intelligence division: start with [docs/handoff/CLAUDE_CODE_HANDOFF.md](docs/handoff/CLAUDE_CODE_HANDOFF.md). Platform work needs an explicit request from the user.
- Plan first when a change touches `packages/shared-contracts/` or a safety rule.
- Delegate to subagents only with separate file ownership, and only one may edit a given file.
- In hosted sessions the assigned branch may differ from the names in `GIT_WORKFLOW.md`. Use the assigned branch and say so in the pull request.
