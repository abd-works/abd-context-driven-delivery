# Crate-01: Agent BDD's four fidelity rules files are byte-for-byte copies of BDD's and apply to every spec file

- **Title** - An install at 834b670f4 writes `rules/practices/agent-bdd/agent-bdd-{behavior,realization,development,hardening}.md`, identical to BDD's own four rules files with the same `paths:` (`**/*_spec.py`, `**/*spec.ts`, ...), so every edit of any spec loads BDD's fidelity rules twice, and four `agent-bdd-*` fidelity skills and MCP tools appear beside BDD's with the same description.
- **Charter** - 6, Install publishes what changed. Card d9b0de98af19.
- **Tester** - Crate
- **Story** - Register and install toolsets / Install markdown files. No scenario covers which fidelity tools a practice that builds on another practice (Agent BDD on BDD) publishes.
- **Module and class** - `cdd_guidance/practices/agent_bdd/agent_bdd.py`, *AgentBdd*, which since main (bed8e8e59) subclasses *Bdd* instead of *PracticeGuidance*, so it inherits BDD's fidelities and their rules; written by *RulesInstallation* / *SkillInstallation* in `harness/installation/installer.py` (*InstallRun._install_toolset*).
- **Severity** - wrong result (duplicate rules in every spec edit's context, and two tools with one description that an agent cannot tell apart)

## Steps

Sandbox `C:\dev\_hardening\every-view\install`, env from its `env.sh` (CDD_HOME, USERPROFILE, HOME, APPDATA, LOCALAPPDATA, CLAUDE_CONFIG_DIR into the sandbox, CDD_SERVER_PORT=48106, PYTHONUTF8=1).

1. `git clone --local` the repo to `m`, `git -C m checkout bed8e8e59`, `python scripts/install.py --ide Claude` from `m`.
2. `git -C m checkout 834b670f4`, `python scripts/install.py --ide Claude` again from `m`.
3. `diff m/.claude/rules/practices/agent-bdd/agent-bdd-development.md m/.claude/rules/practices/bdd/bdd-development.md` - no difference. Same for behavior, realization, hardening.
4. `ls m/.claude/skills | grep agent-bdd` - `practices-agent-bdd-agent-bdd-behavior`, `-development`, `-hardening`, `-realization`, each `description: Implement BDD tests with production code.` (etc.) and `Use MCP tool: agent-bdd-development()`.

## Expected

Agent BDD's own rules (`rules/practices/agent-bdd.md`) apply to agent specs only (`**/*agent_spec*`, `**/.agent_bdd_sessions/**`), as `agent_bdd.md` says. An ordinary `_spec.py` gets BDD's rules once. If Agent BDD works "at BDD's fidelities", its fidelity rules either are not published again or are scoped to agent specs, and its fidelity tools say they are for agent specs.

## Actual

Four new rules files in `rules/practices/agent-bdd/` identical to `rules/practices/bdd/*` (same description, same `paths:` globs over every spec), so Claude Code loads each BDD fidelity rule twice for any `*_spec.py`. Four new skills `practices-agent-bdd-agent-bdd-*` with BDD's descriptions word for word. Upgrade from main adds them; main had none.

Also with `--ide Cursor`: the upgrade writes `rules/practices/agent-bdd/agent-bdd-*.mdc` and `skills/practices/agent-bdd/agent-bdd-*/SKILL.md` the same way.

## Tier that should catch it

Unit: an installer spec that installs a practice built on another (AgentBdd on Bdd) and checks no two rules files share both body and paths. No test checks that a subclassed practice's inherited fidelities are published with their own scope.
