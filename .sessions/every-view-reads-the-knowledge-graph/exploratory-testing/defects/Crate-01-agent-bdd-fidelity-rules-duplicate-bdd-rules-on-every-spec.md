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

## Triage and fix (Bolt, card 1b0cab750653)

- **Status:** confirmed. **Severity:** wrong result (each BDD fidelity rule loaded twice for every spec file).
- **Reproduced** at unit tier: installing Agent BDD's and BDD's rules through a real `RulesInstallation` writes `agent-bdd/agent-bdd-{behavior,development,hardening,realization}.md` beside `bdd/bdd-*.md`.
- **Root cause:** Agent BDD's document writes no fidelity rules, so each fidelity reads its rules section from BDD's document (`AssetLocation._extract_section`, `based_on`), and `RulesInstallation` wrote that section again under Agent BDD's name, with BDD's `paths:`.
- **Fix:** `harness/markdown/markdown.py`: `AssetLocation.is_read_from_built_on` says a section comes from the document of the practice its owner builds on, its own document writing none; a collection read that way carries it (`MarkdownCollection.is_read_from_built_on`). `harness/installation/files.py`: `RulesInstallation.write` writes no rules file for such a collection, since the practice built on installs it under its own name and scope. Agent BDD's own shared rules (`agent-bdd.md`, scoped to agent specs) are still written. An upgrade removes the four old files, as an install removes everything the last one recorded before it writes.
- **Test:** `cdd_guidance/practices/agent_bdd/agent_bdd_spec.py`, "with its rules installed beside BDD's" (red before: the four `agent-bdd/agent-bdd-*.md` files).
- **Not changed:** the four `practices-agent-bdd-agent-bdd-*` fidelity skills and MCP tools stay, with BDD's descriptions. They run Agent BDD's own `generate_output`, so they are not plain copies; saying they are for agent specs means writing Agent BDD's own fidelity overviews in `agent_bdd.md`, a guidance change for whoever owns that practice.

## Follow-up (Bolt, card 95c9434b40a7, commit 6fbb92fd9)

- The agent-bdd fidelity skills and MCP tools now carry Agent BDD's own descriptions: `agent_bdd.md` has a Fidelities block with an Overview of its own for each fidelity (hardening had none at all and was listed as "overview").
- A fidelity block that gives no settings, in a practice built on another, takes them from the same block of that practice's document (`GuidanceCollection.child`, `PracticeGuidance.built_on_block`), so Agent BDD keeps BDD's stage, formats and outputs, and its guidance, scaffold and rules stay BDD's; no Agent BDD fidelity rules file is installed, as before.
- Test: `agent_bdd_spec.py` "with a fidelity's skill and tool described" (red before: behavior described as BDD's).
