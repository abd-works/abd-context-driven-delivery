# Crate-02: A project whose config still names `cdd_web_domain_access` installs no architecture pattern at all, and the install says nothing

- **Title** - After the rename of the pattern `cdd_web_domain_access` to `cdd_architecture`, a project whose `.context/config.json` `guidelines` list still names the old name gets neither pattern installed, and the install prints, records and colours nothing about the name it could not find (diagnostics green).
- **Charter** - 6, Install publishes what changed. Card d9b0de98af19.
- **Tester** - Crate
- **Story** - Register and install toolsets / Install markdown files. No scenario covers a `guidelines` entry that names no guideline.
- **Module and class** - `harness/installation/project_guidelines.py`, *ProjectGuidelines.chosen* / *uses* (an unknown name in the list is skipped silently), and `harness/installation/context_config.py`, *ContextConfig.guidelines*; `harness/installation/installer.py` *Installer.repository_toolsets* and *InstallDiagnosis* report nothing.
- **Severity** - wrong result (a person who upgrades loses the pattern's skill, rules and MCP instructions without knowing)

## Steps

Sandbox `C:\dev\_hardening\every-view\install`, env from its `env.sh` (CDD_HOME, USERPROFILE, HOME, APPDATA, LOCALAPPDATA into the sandbox, CDD_SERVER_PORT=48106, PYTHONUTF8=1).

1. `mkdir oldcfg\.context` and `git show bed8e8e59:.context/config.json > oldcfg\.context\config.json` (main's config, whose `guidelines` list names `cdd_web_domain_access`, `cdd_claude_mod`, `lern_domain_driven`). This is any project configured before the rename.
2. From a checkout at 834b670f4: `python scripts/install.py --ide Claude --path <sandbox>\oldcfg\.claude` - exit 0.
3. `ls oldcfg\.claude\skills | grep pattern` - only `patterns-cdd-claude-mod` and `patterns-lern-domain-driven`.
4. Read `oldcfg\.claude\diagnostics.json` - `green`, nothing about `cdd_web_domain_access`.

## Expected

A `guidelines` name that matches no guideline is reported (printed and in the diagnosis, at least yellow), ideally naming the guideline it was renamed to (`cdd_architecture`), so the person fixes their config. The module context says a project's own list decides which guidelines it uses; it does not say a misspelt or retired name is dropped without a word.

## Actual

```
mcp: running (pid 33564, pinned ...\cdd-home\runtime), cdd plugin: watched, cdd-board: watched, prompt-queue: watched
runtime language adapters: copied to ...
```

No pattern for web domain access / architecture installed; diagnosis green, `toolset 0 -> 69`, no mention of the name.

## Tier that should catch it

Unit: a *ProjectGuidelines* spec with a config naming a guideline no class has, expecting it to be reported (`unknown` or similar). Specs only test names that exist.

## Triage (Wrench, card 05d90f80370c)

- **Status** - confirmed. Reproduced in `C:\dev\_hardening\every-view\wrench` with main's config (bed8e8e59) in a project folder: at 834b670f4 *ProjectGuidelines.chosen* skips a listed name that matches no guideline, and nothing reads the list for such names.
- **Severity** - wrong result, as reported.
- **Fix** - *ProjectGuidelines.not_found(toolsets)* answers each name the project's own list writes that matches no guideline (shipped or the project's own) and no toolset class's name (a practice such as `ddd`), each a *GuidelineNotFound* whose notice names the config and the name and, for a guideline CDD renamed (`RENAMED_GUIDELINES`: `cdd_web_domain_access` to `cdd_architecture`), the name to write instead; otherwise "correct or remove it". *InstallRun* prints each for a run of every toolset, keeps them in `warnings`, and *InstallDiagnosis* reports them and is at least yellow.
- **Verified for real** - install into a project holding main's config: exit 0, the line `...\oldcfg\.context\config.json lists the guideline cdd_web_domain_access, which CDD renamed cdd_architecture; write cdd_architecture in its place, or nothing of it is installed` printed, `diagnostics.json` yellow with that line in its report. This repository's own config gives no warning.
- **Tests** - `harness/installation/project_guidelines_spec.py` ("that lists a guideline CDD renamed and one CDD never had", "that lists no guidelines of its own"), `harness/installation/install_diagnostics_spec.py` ("with a warning the install gave"), `harness/installation/installer_spec.py` ("the installer of a project whose config lists a guideline CDD renamed").
