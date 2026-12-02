# Bug report: long filenames and Cursor-specific implementations

Reviewed 2026-12-02 at `f9bac5ddd`. Scope: tracked paths, IDE installation and hook dispatch, and Cursor dependencies in shared tools. P1 means a feature is unavailable or existing user configuration is lost; P2 means a portability or feature gap; P3 means misleading guidance. No product files were changed.

## Summary

| ID | Priority | Finding | Evidence |
|---|---|---|---|
| FN-01 | P2 | Archived defect reports use sentence-length filenames. | Measured |
| FN-02 | P1 | On Windows, cloning or checking out fails unless Git allows long paths; no clone location under 11 characters avoids it. | Reproduced with Git 2.53.0.windows.1 |
| CU-01 | P1 | The VS Code installer publishes Cursor-style hooks that the Copilot harness cannot discover or dispatch as written. | Source, official contract, and payload probe |
| CU-02 | P1 | Installing CDD's Cursor `afterAgentResponse` hook drops existing user hooks for that event. | Reproduced in memory |
| CU-03 | P2 | Shared toast handling installs and writes only to Cursor, without checking which IDE sent the event. | Destination probe and source |
| CU-04 | P2 | The hook exercise script verifies per-fidelity injection against Cursor's handler file even for other installs. | Source trace |
| CU-05 | P3 | Session diagnostics tell users to read the Cursor folder regardless of where the result was written. | Verified against a VS Code install target |

## Filename findings

The inventory used the 6,218 entries from `git ls-files -z`. Basenames include the extension. Absolute lengths use the 34-character checkout root `**\**\abd-context-driven-delivery`, plus one separator. The 100- and 120-character filename thresholds are review cutoffs, not filesystem limits. The hard limit is Git for Windows': with `core.longpaths` off, it refuses to create any file or directory whose absolute path is 260 characters or more ([legacy `MAX_PATH`](https://learn.microsoft.com/en-us/windows/win32/fileio/maximum-file-path-limitation) counts the terminating NUL), even when Windows' `LongPathsEnabled` is on (see FN-02).

| Measure | Result |
|---|---:|
| Basenames at least 100 / 120 characters | 32 / 12 |
| Longest filename or directory component | 160 |
| Absolute paths of 259 characters (no remaining room) | 2 |
| Absolute paths of at least 260 characters | 17: 16 in `.retired`, 1 in `.sessions` |
| Longest tracked relative / absolute path | 248 / 283 |
| Longest path outside `.retired` and `.sessions`, relative / absolute | 216 / 251 |
| Files Git fails to check out at this root without `core.longpaths` | 17: 16 in `.retired`, 1 in `.sessions` |
| Files that fail in the prescribed hardening worktree (59-character root) | 96: 62 retired, 1 archived session, 33 active guidance |
| Longest clone root that checks out cleanly: whole repo / without `.retired` / without `.retired` and `.sessions` | 10 / 32 / 42 characters |

### FN-01: Archived defect reports use sentence-length filenames

All 32 basenames at or above 100 characters are in the same [archived defect directory](../.sessions/_complete/release-1-2-fixes/exploratory-testing/defects/). The [longest report](../.sessions/_complete/release-1-2-fixes/exploratory-testing/defects/r3-lens-02-story-tests-of-a-story-directly-under-an-epic-and-each-contexts-bounded-context-md-are-no-fidelitys-files-so-the-graph-view-leaves-their-nodes-out.md) is 160 characters by itself and 261 with this checkout root. The [tester instructions](../cdd_guidance/agents/exploratory-testing/tester.md#L31) say to use `<name>-<number>-<short-title>.md` but set no budget. The body already has a title field.

**Recommendation:** Use a stable defect ID and a bounded slug (for example, 80 characters total including `.md`), and keep the sentence in the body. Rename existing outliers with their references, and check new defect filenames by scope rather than applying the same naming rule to all paths.

### FN-02: Git cannot check out the repository on Windows without `core.longpaths`

**Reproduction (Git 2.53.0.windows.1, `LongPathsEnabled=1` in the registry):** Clone `f9bac5ddd` with `git -c core.longpaths=false clone <repo> <root>`.

| Clone root | Result |
|---|---|
| `%TEMP%\lp\a` (38 characters) | Exit 128. 24 `unable to create file ...: Filename too long` errors, then `Clone succeeded, but checkout failed`; `git status` lists all 6,243 entries as deleted. |
| A 111-character root | Exit 128. `fatal: cannot create directory at '.retired/.../cascade-trait-changes-on-ability-rank-alteration': Filename too long` stops the checkout at the first long directory. |

The 24 failing files are exactly the tracked files whose absolute path is 260 characters or more; the longest file that succeeded was 259. A synthetic repository confirmed directories of 246–255 characters check out, so files and directories share the same 260-character limit. Git for Windows enforces this limit itself, so enabling Windows long paths alone does not help: only `core.longpaths=true` does. It is set here only in the user's global `~/.gitconfig`, which is why this checkout works.

**Why the earlier check missed it:** The first version of this report used `git hash-object` on existing files. That command is passed a relative path (at most 248 characters), so it never reaches the limit. Only checkout writes the absolute paths.

**Where it breaks:**

- **Any fresh Windows clone.** The longest tracked path is 248 characters, so only a clone root of 10 characters or less (such as `C:\src\cdd`) checks out without the setting. At this checkout's own root (34 characters), 17 files fail.
- **Hardening worktrees.** The [exploratory-testing supervisor](../cdd_guidance/agents/exploratory-testing/supervisor.md#L24) prescribes `C:\dev\abd-context-driven-delivery-hardening\<area>`. At that 59-character root, 96 files fail, including 33 active files under `cdd_guidance/patterns` and `cdd_guidance/practices`, so removing `.retired` is not enough.
- **Plain Git and IDE Git integrations.** CDD's own [Git wrapper](../harness/git/git.py#L49) passes `-c core.longpaths=true` on every call, and [run worktrees](../harness/release/run_worktree.py#L90) account for it, so CDD-created worktrees check out. Commands run by a person, the IDE, or CI outside that wrapper do not get the setting. No setup documentation (`README.md`, `AGENTS.md`, `scripts/cloud-setup.sh`) mentions it.

**Causes:** The [longest retired fixture](../.retired/harness/transformers/fixtures/mm3e/temp/stories/tests/configure-powers/configure-general-effect/apply-healing-check-and-remove-damage-condition-from-most-severe/apply_healing_check_and_remove_damage_condition_from_most_severe_story.test.py) is 283 characters at this root even though its filename is only 78. It repeats the story slug in the parent directory and filename. Active guidance also has paths that are long for a different reason: the [longest active example](../cdd_guidance/patterns/oss_portal_domain_driven/practices/ddd/model/typescript/_examples/version-breaking-changes/repaired/src/summer-camp-service/summer-camp-service-proxy/apiproxy/policies/json-threat-protection.xml) has a 26-character filename but a 216-character relative path. The limit therefore depends on the checkout/worktree location, not just filenames.

**Recommendation:**

1. **Immediate:** Document `git config --global core.longpaths true`, or `git clone -c core.longpaths=true ...`, as a Windows prerequisite in the README setup. The `-c` form also saves the setting in the clone.
2. **Fix:** Shorten paths so a clone works without the setting. Remove or flatten `.retired/harness/transformers/fixtures/mm3e/temp/...`; don't repeat the story slug in both the directory and filename; move the archived defect report under FN-01. Shorten active `cdd_guidance/patterns/oss_portal_domain_driven/.../_examples/...` paths so hardening worktrees fit.
3. **Guard:** Add a unit check that the longest relative path in `git ls-files` fits a documented root budget. For example, 199 characters allows a 59-character worktree root (`root + 1 + path <= 259`). Use the tracked index, not the disk, so ignored caches don't count.

## Cursor-specific findings

### CU-01: VS Code hooks use Cursor's discovery and payload conventions

[IdeLayout](../harness/installation/ide_layout.py#L82) enables hooks for VS Code, and [HookInstallation](../harness/hooks/hook_installation.py#L33) puts `hooks.json` directly in the IDE folder. Its [command entries](../harness/hooks/hook_installation.py#L105) have `timeout` and `failClosed`, not Copilot's documented `type: command` and `timeoutSec`. The [VS Code Copilot hook guide](https://code.visualstudio.com/docs/agent-customization/hooks) documents workspace files at `.github/hooks/*.json`. Moving the manifest alone is insufficient: [HookPayload](../harness/hooks/hook_server.py#L71) reads `hook_event_name` and `tool_name`, not Copilot's camelCase fields. A Copilot-shaped `preToolUse` payload produced empty event and tool names in a direct probe; [dispatch](../harness/hooks/hook_server.py#L533) returns before invoking handlers when the event is empty.

**Impact:** A successful VS Code install is not evidence that automatic hook logging, rule injection, or the hook-based MCP restart runs in a Copilot session. This does not imply manually invoked MCP tools are broken.

**Recommendation:** Give each supported hook host its own manifest writer and input/output conversion at the boundary, leaving internal handlers shared. If a host is not supported, report that rather than publishing a nonfunctional manifest. Verify the VS Code manifest and payload contract with fixtures, then check one harmless event in a trusted Copilot session. Kilo also takes the shared install branch; its runtime contract was not verified here.

### CU-02: Installing one Cursor hook removes unrelated commands

[The writer](../harness/hooks/hook_installation.py#L85) says it preserves user hooks. It first removes entries matching CDD's dispatch command, but [the `afterAgentResponse` branch](../harness/hooks/hook_installation.py#L116) then replaces the entire event bucket. [The MCP server setup toolset](../harness/mcp/server_hooks.py#L34) provides that event in ordinary hook-enabled installs. Starting with an existing user command in each of `afterAgentResponse` and `preToolUse`, the same merge methods retained the latter but replaced the former with only CDD's command.

**Recommendation:** Preserve unrelated commands. If the host imposes a one-command limit for this event, report the conflict and leave the user configuration intact instead of silently overwriting it. Add a test with an existing user command and a reinstall.

### CU-03: Shared toast handling has ungated Cursor-only side effects

[The `preToolUse` handler](../tools/prompt_notify/prompt_notify.py#L81) installs the extension before determining whether there is anything to toast. [The installer method](../tools/prompt_notify/prompt_notify.py#L135) unconditionally copies to `~/.cursor/extensions`; [the notice destination](../tools/prompt_notify/prompt_notify.py#L272) is always `.cursor/prompt-notify-toast.json`. A temp-path probe verified both destinations, with the copy mocked. The shared [hook dispatcher](../harness/hooks/hook_server.py#L541) passes only `workspace_roots` to the notifier; payloads naming only `cwd` provide no toast destination, even when the dispatcher knows the project. This is a separate limitation after hook transport works.

**Recommendation:** Pass the originating host and normalized workspace information to the notifier. Only the Cursor adapter should install or write Cursor artifacts. For other hosts, use an explicitly supported notification mechanism or skip notifications without touching Cursor folders.

### CU-04: The hook exercise script always reads Cursor's handler registry

[The live probe](../scripts/exercise_hooks.py#L87) asks the checkout daemon, which [loads handler refs from installed IDEs](../harness/hooks/hook_server.py#L478). But the per-fidelity [exercise](../scripts/exercise_hooks.py#L171) uses [a server built from `.cursor/hook-handlers.json`](../scripts/exercise_hooks.py#L103). With a non-Cursor registry only, the selected file is missing and supplies no refs; with a stale Cursor registry, the exercise checks the wrong set. This can make a valid handler registry look broken or leave the active registry untested. The script also generates a Cursor-shaped event, so even a passing exercise is not proof of actual IDE delivery.

**Recommendation:** Select the install under test explicitly or use the same registry resolution as the daemon, and distinguish synthetic dispatch checks from IDE delivery tests. Cover a non-Cursor-only checkout and coexisting registries.

### CU-05: Session diagnostics publish the wrong result path

[The published instructions](../cdd_guidance/diagnostics/session_diagnostics.py#L27) point to `.cursor/diagnostics.json`. The method actually writes to the [call project's installer target](../harness/diagnostics/call_diagnostics.py#L35), which [owns its diagnostics path](../harness/installation/install_target.py#L80). For a VS Code target the probe resolved `.github/diagnostics.json`; with a stale Cursor result present, the instructions could send a user to the wrong report.

**Recommendation:** Refer to the selected install folder, as [other diagnostics guidance](../harness/diagnostics/guidance_diagnostics.py#L27) does, or include the resolved path in the result. Test what the published instructions say for a non-Cursor install.

## Cursor-specific by design

The [IDE layout](../harness/installation/ide_layout.py) is the intended place for per-host settings and MCP conventions. The [older daemon-address fallback](../harness/hooks/hook_daemon.py#L238) and [shared-rule retirement](../space/session/chat_injections.py#L91) target legacy Cursor files, not current shared storage. The [agent-BDD CLI backend](../cdd_guidance/practices/agent_bdd/agent.py#L21) intentionally defaults to `cursor-agent` and has a separate in-chat path. The Files app deliberately uses [Cursor-style defaults for folding](../harness/files_app/app/files/files-fold-keys.ts#L12) and [syntax colors](../harness/files_app/app/files/files-theme.ts#L19). These are not defects by themselves; the findings above concern shared behavior or a documented preservation guarantee.
