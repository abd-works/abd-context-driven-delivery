# sparky-07: pattern hooks never run in a project with no guidelines list, though it uses those patterns everywhere else

**Title** - The hook server decides whether a pattern's hook runs from the project's own `guidelines` list alone, so in a project with no list (which uses CDD's list for its tools, install, overlays and graph) every pattern hook is off, including one for a pattern installed into that very project.

**Charter** - Sparky, theme 1. **Tester** - Sparky.

**Story** - no scenario covers this. `ProjectGuidelines` docstring and CDR 0005: "A project with no list uses those CDD's own config lists, and with neither list every guideline"; "Every reader that lists, applies, chooses, or installs patterns asks the project's guidelines rather than the process's registry."

**Module and class** - `harness/hooks/hook_server.py` `HookHandler._pattern_enabled` calls `ContextConfig(root).uses_guideline(pattern)`, which is false whenever `guidelines()` is `None`; it does not ask `PROJECT_GUIDELINES.of(root).uses(pattern)`.

**Severity** - wrong result.

**Steps**
1. Sandbox env as in sparky-06.
2. `work/beta/.context/config.json` = `{"guidelines_folder": "guidelines"}` (no list); `guidelines/lern_domain_driven/lern_domain_driven.py` defines `class LernDomainDriven(Pattern)` with `@hook("postToolUse") def mark_edit(...)` returning `{"additional_context": "HOOK-OF-beta"}`.
3. Install into `work/beta/.cursor` as in sparky-06: the install publishes `cdd_claude_mod`, `cdd_web_domain_access` and beta's own `lern_domain_driven`, and `hook-handlers.json` lists `mark_edit`.
4. In one process: `PROJECT_GUIDELINES.of(beta).own_classes` (so the package imports, see sparky-06), `PROJECT_GUIDELINES.of(beta).uses("lern_domain_driven")`, then `HookServer.from_handlers(beta/.cursor/hook-handlers.json, repo=<build>).dispatch(HookPayload({"hook_event_name": "postToolUse", "workspace_roots": [beta], "tool_name": "Write", "tool_input": {"file_path": beta + r"\src\x.py"}}))`.
5. Control: alpha, which lists its pattern, answers `HOOK-OF-alpha` the same way.

**Expected** - `uses` is `True` and the hook answers `additional_context: HOOK-OF-beta`, as for alpha.

**Actual** - `uses("lern_domain_driven")` is `True`, but the dispatch answers `{'permission': 'allow'}`: the handler is never enabled. The same holds for any shipped pattern that gains a hook, in every project without a list.

**Tier that should catch it** - unit (`harness/hooks/hook_spec.py`: a pattern toolset with a hook, a project with no list, CDD's list naming the pattern). The hook specs cover a project that lists or leaves out the pattern, not one with no list.

## Triage (Patch)

**Confirmed, wrong result (medium).** With the sparky-06 fix in, the real hook command in sandbox `work/beta` (no list, its own `lern_domain_driven` with a hook) answered `{"permission": "allow"}`: `HookHandler._pattern_enabled` asked `ContextConfig.uses_guideline`, which is false whenever a project has no list. It also ran a shipped pattern's hook beside a project's own copy of that pattern, and would have raised on a config that does not parse.

**Flow B** (pattern hook gating is covered in `harness/hooks/hook_spec.py`). Tests first, seen failing: a pattern CDD's own list names runs in a workspace with no list (this replaces the old example "should skip a pattern when the workspace has no config.json", which held the defect), one CDD's list leaves out is skipped, a workspace's own copy of a shipped pattern runs in place of the shipped one, and a config that does not parse skips the pattern without failing the event.

**Fix** - `ProjectGuidelines.works_with(guideline_class)`: the project uses the name and the class is the one `chosen` gives under it. `HookHandler.is_enabled` asks it for each project the event's edits fall under (a config that cannot be read counts as no pattern, as the cdd server serves it none), using `guideline_name` rather than reading `toolset.pattern`; the per-handler `ContextConfig` cache and `_config_of` are deleted. After the fix the real hook command answers `HOOK-OF-beta` and `HOOK-OF-alpha`. Docs: CDR 0005, `installation-model.md`, `hooks-model.md` and `.drawio` (the hook server reads *ProjectGuidelines*, not *ContextConfig*), `hooks-runtime-model.md`.
