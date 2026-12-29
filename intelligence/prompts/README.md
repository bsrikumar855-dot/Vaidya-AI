# Prompts

No prompt exists yet. When one does, store it as `<agent>/<name>.v<N>.md`. A released version is immutable; a change is a new version. Every `AgentRun` records its `prompt_version`.

Each prompt must delimit untrusted text as data, name its output contract, forbid self-reported confidence and have an injection test. See [PROMPT_INJECTION_DEFENSE.md](../../docs/security/PROMPT_INJECTION_DEFENSE.md).
