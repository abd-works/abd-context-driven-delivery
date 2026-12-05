# Crate-05: A mod missing from the code the install serves is still reported "watched", and its old published copy stays loaded

- **Title** - When the commit an install pins no longer has a mod's plugin manifest (`tools/prompt_queue/.claude-plugin/plugin.json`), the install prints `prompt-queue: watched`, keeps the copy published from the previous commit in `claude-plugins/prompt-queue`, keeps it in the marketplace listing and in `CLAUDE_CODE_PLUGIN_DIRS`, and says nowhere that the served code does not publish that plugin. The plugin lines are worked out before the install repins the server, so they describe the previous code.
- **Charter** - 6, Install publishes what changed. Card d9b0de98af19.
- **Tester** - Crate
- **Story** - Register and install toolsets / Install markdown files / Publish Mods For Every Chat ("Load each cdd plugin from the cdd home's fixed folder"). No scenario covers a mod the served code stops publishing.
- **Module and class** - `harness/mcp/claude_marketplace.py` *PublishedMods.every* (drops a declared mod, `cdd-mod.json`, whose `plugin.json` is missing, without a word) and *ClaudeMarketplace.publish_mods* / *_write_listing* (lists every folder still holding a manifest, however old); `harness/mcp/mcp_server.py` *McpChannelServer.ensure_running* runs `install_plugins()` in `stand_up`, before `scripts/install.py` `_install_toolsets` calls `server.served.keep_pinned_current()`, which repins and publishes the new commit's mods but installs no plugin.
- **Severity** - misleading message (chats keep loading a plugin the served code no longer has, and the install says all is well)

## Steps

Sandbox `C:\dev\_hardening\every-view\install`, env from its `env.sh` (CDD_HOME, USERPROFILE, HOME, APPDATA, LOCALAPPDATA into the sandbox, CDD_SERVER_PORT=48106, PYTHONUTF8=1).

1. Clone `m` installed at 834b670f4 with `python scripts/install.py --ide Claude` (home pinned to it; `cdd`, `cdd-board`, `prompt-queue` watched).
2. In `m`: `git checkout -b crate-missing-plugin`, `git rm tools/prompt_queue/.claude-plugin/plugin.json`, commit (stands for any commit where a mod's manifest is missing or the mod was removed).
3. `python scripts/install.py --ide Claude` from `m`.
4. `cat cdd-home/runtime.json` - commit `c355084c5`, which has no `tools/prompt_queue/.claude-plugin/`. `cat cdd-home/claude-plugins/prompt-queue/.claude-plugin/plugin.json` - the old manifest, version `0.1.0-1e0e353554d2`. `cdd-home/claude-plugins/.claude-plugin/marketplace.json` still lists `prompt-queue`; `home/.claude/settings.json` still names `chat-plugins\prompt-queue`.

## Expected

The install reports each mod as the code it now serves publishes it: a mod declared (`cdd-mod.json`) whose manifest is missing is named, such as `prompt-queue: not published by c355084c5 (no .claude-plugin/plugin.json)`, and a plugin the served code no longer publishes is withdrawn from the listing and the watched folders, or at least reported as stale. The plugin lines describe the code the install leaves serving, not the code it replaced.

## Actual

```
mcp: running (pid 60540, pinned ...\cdd-home\runtime), cdd plugin: watched, cdd-board: watched, prompt-queue: watched
cdd server: running (pid 27620, pinned ...\cdd-home\runtime)
runtime language adapters: copied to ...
```

`prompt-queue: watched` is printed by the server from before the repin (pid 60540); the repinned server (pid 27620) serves code with no prompt-queue plugin, and the old copy stays loaded. From the same order, I expect a mod added in the new commit is published but not watched (not added to `CLAUDE_CODE_PLUGIN_DIRS`) until a second install; I read this from the code and did not run it.

## Tier that should catch it

Unit: *PublishedMods* with a `cdd-mod.json` and no `plugin.json`, expecting it reported; *ClaudeMarketplace* listing after a repin onto code without a mod. Heavy: install, repin onto a commit without a mod, check the install's lines and the listing. No spec repins onto code with a different set of mods.

## Triage (Wrench, card d662273de7bb)

- **Status** - confirmed, partly fixed. I did not rerun the two-install repin for real: it needs a non-worktree clone plus a pinned runtime (about 1 GB) with under 3 GB free on C:. Confirmed from Crate's log (the `prompt-queue: watched` line came from pid 60540, the server before the repin) and from the code: `scripts/install.py` `_install_toolsets` runs `installer.install` (whose stand-up installs the plugins from the code served then) before `server.served.keep_pinned_current()` repins and publishes the new commit's mods, and nothing installs the plugins after.
- **Severity** - misleading message, as reported.
- **Fixed (my area, `scripts/install.py`)** - when the install moves the server onto the checkout's commit, it installs the plugins again from the code now served and prints their lines after the `cdd server:` line, so the lines describe the code left serving and a mod the new commit adds is watched at once. Test: `scripts/install_spec.py`, "a plain install that moves the server onto the checkout's commit".
- **Fixed (harness/mcp, with the lead's go-ahead)** - *PublishedMods.unpublishable* lists each declared mod without its `plugin.json`. *ClaudeMarketplace.not_published* names each one as `prompt-queue: not published by the code served, <mod folder> has no .claude-plugin/plugin.json`. *ClaudeMarketplace.publish_mods* takes away every plugin folder the code no longer publishes before it writes the listing. *McpChannelServer.install_plugins* prints those lines, then *ClaudePlugins.withdraw_all_but* takes away the home's fixed folder (`chat-plugins/<name>`) and drops it from `CLAUDE_CODE_PLUGIN_DIRS`, printing `<name>: withdrawn, the code served no longer publishes it`. Folders of other homes are left alone. Tests: `harness/mcp/cdd_home_spec.py`, "whose prompt queue mod has since lost its manifest", and `harness/mcp/claude_plugins_spec.py`, "the plugins a cdd home has Claude Code load, once the code it serves stops publishing a mod". Not rerun for real (disk).
