---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Install Markdown Files <!-- id:ep-r6rcwx -->

> Evidence: written on 2026-11-19 from the defects exploratory testing round 1 confirmed in install
> (`.sessions/release-1-2-fixes/exploratory-testing/defects/bolt-*.md`). Each scenario states a behaviour a source
> already promised; the source is named in the story's evidence. The stories of this sub-epic that had no confirmed
> defect have no scenarios here yet.

## Story: Store Install State <!-- id:st-1o224q -->

### Evidence

| Source | Note |
|--------|------|
| `harness/installation/.context/module-context.md` | "`/clean` removes what it wrote"; "one server installs many projects" |
| `harness/installation/installer.py` *ToolsetInstallFailed* | the install stops "so no IDE folder is left with part of a toolset" |
| bolt-01, bolt-03, bolt-06, bolt-13 | the defects each scenario closes |
| `harness/installation/install_record_spec.py`, `install_lock_spec.py`, `install_target_spec.py` | unit tier |
| `harness/installation/install_record_heavy_spec.py` | heavy tier: the real installer, and two installs in two processes |

#### Scenario: Clean one IDE folder after another was installed into <!-- id:sc-jkv69m -->

*Given* shop has CDD installed into shop/.cursor <!-- id:st-meehee -->  
  *And* CDD is then installed into shop/.claude <!-- id:st-sfpa5f -->  
*When* the Person cleans shop/.cursor <!-- id:st-ov07ye -->  
*Then* the files the install wrote into shop/.cursor are removed <!-- id:st-c94l5z -->  
  *And* the install in shop/.claude is left as it is <!-- id:st-gg627b -->

#### Scenario: Keep the install folder as its whole path <!-- id:sc-4ni6oy -->

*Given* the Person works in C:/work/shop <!-- id:st-xby8b7 -->  
*When* the Person installs CDD into the path .claude <!-- id:st-7ex1xz -->  
*Then* the record in C:/work/shop/.claude names the folder C:/work/shop/.claude <!-- id:st-8rpw76 -->  
  *And* a clean run from any other directory removes the files that install wrote <!-- id:st-cybi30 -->

#### Scenario: Know the files of an install that stopped halfway <!-- id:sc-i75p3p -->

*Given* an install into shop/.cursor has written the generate skill <!-- id:st-lcl3vk -->  
*When* the install stops at a toolset it cannot publish <!-- id:st-e5e853 -->  
*Then* the record in shop/.cursor lists the generate skill <!-- id:st-rf8t8r -->  
  *And* a clean of shop/.cursor removes it <!-- id:st-kkgs47 -->

#### Scenario: Run two installs into one folder at the same moment <!-- id:sc-mf6qbq -->

*Given* shop/.cursor holds a finished install <!-- id:st-62z5co -->  
*When* two installs into shop/.cursor start at the same moment <!-- id:st-so2zuu -->  
*Then* the second waits for the first <!-- id:st-eez3ix -->  
  *And* both finish <!-- id:st-qfoamq -->  
  *And* every file the record lists is in shop/.cursor <!-- id:st-l4gal2 -->

#### Scenario: Refuse an install while another outlasts the wait <!-- id:sc-6p0nhs -->

*Given* an install is running in shop/.claude as process 4812 <!-- id:st-rehdda -->  
*When* a second install into shop/.claude has waited as long as it waits <!-- id:st-p7ebs2 -->  
*Then* the second is refused, naming shop/.claude and process 4812 <!-- id:st-k84egx -->

#### Scenario: Take over the lock a stopped install left <!-- id:sc-gv348h -->

*Given* shop/.claude holds the lock of an install whose process is gone <!-- id:st-l9e9ww -->  
*When* the Person installs CDD into shop/.claude <!-- id:st-46d0hr -->  
*Then* the install runs <!-- id:st-mg8vfc -->

## Story: Choose Where To Install <!-- id:st-r7z67e -->

### Evidence

| Source | Note |
|--------|------|
| `scripts/install.py --help` | "IDE name: Cursor, VS Code, Kilo, or Claude" |
| `scripts/install.py` `_chat_folder_refusal` | a chat folder that is no project is refused with exit 3, so the board mod stays quiet at chat start |
| bolt-02, bolt-04, bolt-11 (the empty name only) | the defects each scenario closes |
| bolt-10 | the person's answer: a path whose parent folder does not exist is refused |
| `harness/installation/ide_layout_spec.py`, `install_target_spec.py`, `scripts/install_spec.py` | unit tier |

#### Scenario: Name the IDE in another case <!-- id:sc-yfuf5z -->

*Given* shop has no CDD installed <!-- id:st-9ybnax -->  
*When* the Person installs CDD for the IDE claude <!-- id:st-kjqy20 -->  
*Then* CDD is installed for Claude, into shop/.claude <!-- id:st-efcc07 -->

#### Scenario: Refuse a name that is no IDE <!-- id:sc-nhtlvt -->

*Given* shop has no CDD installed <!-- id:st-f1rl5o -->  
*When* the Person installs CDD for the IDE Emacs <!-- id:st-tm9q6o -->  
*Then* the install is refused, naming Emacs and the names it can be: Cursor, VS Code, Kilo, Claude <!-- id:st-p8nowt -->  
  *And* nothing is written <!-- id:st-ws3rfg -->

#### Scenario: Refuse a file as the path <!-- id:sc-y6uxvk -->

*Given* shop/README.md is a file <!-- id:st-kp3fgx -->  
*When* the Person installs CDD into the path shop/README.md <!-- id:st-09mi25 -->  
*Then* the install is refused, saying shop/README.md is a file <!-- id:st-bc0o9f -->  
  *And* nothing is written <!-- id:st-xokngy -->

#### Scenario: Refuse a path whose parent folder does not exist <!-- id:sc-70lt9e -->

*Given* shop has no folder named does <!-- id:st-9yoh5l -->  
*When* the Person installs CDD for VS Code into the path shop/does/not/exist/.github <!-- id:st-hckb8t -->  
*Then* the install is refused, naming shop/does/not/exist as a folder that does not exist <!-- id:st-6w6iuh -->  
  *And* no folder is made under shop <!-- id:st-9k02u5 -->

#### Scenario: Make the IDE folder itself <!-- id:sc-j7ldka -->

*Given* shop exists and has no .claude <!-- id:st-unq2gl -->  
*When* the Person installs CDD for Claude into the path shop/.claude <!-- id:st-uwwbq9 -->  
*Then* shop/.claude is made and CDD is installed into it <!-- id:st-pkvbrh -->

#### Scenario: Refuse an empty path <!-- id:sc-az0t86 -->

*Given* a script passes an unset variable as the path <!-- id:st-b5rwcm -->  
*When* it installs CDD into the path "" <!-- id:st-l7pv12 -->  
*Then* the install is refused, saying the path is empty <!-- id:st-you6uj -->  
  *And* nothing is written into the directory the script runs in <!-- id:st-kl0cfs -->

#### Scenario: Refuse a chat whose folder is not known <!-- id:sc-y13lzs -->

*Given* a chat starts with no folder known <!-- id:st-b1st07 -->  
*When* the board mod installs CDD for the chat's folder "" <!-- id:st-vrs03e -->  
*Then* the install is refused with exit 3, saying the chat's folder is not known <!-- id:st-8fq44z -->

## Story: Refresh The Installer's Own Commands <!-- id:st-vqle39 -->

### Evidence

| Source | Note |
|--------|------|
| `scripts/install.py --help`, `--self` | "Deploy only the Installer toolset (slash /install and /clean, hooks)" |
| `harness/installation/installer.py` `Installer.install` | "Installer-only refresh (`/install` and `/clean` without walking the catalog)" |
| bolt-14 | the defect the scenario closes |
| `scripts/install_spec.py` | unit tier |
| `harness/installation/install_record_heavy_spec.py` | heavy tier |

#### Scenario: Refresh the Installer's commands over a finished install <!-- id:sc-bve5o4 -->

*Given* shop/.cursor holds a finished install with the generate skill <!-- id:st-h2l6hx -->  
*When* the Person runs the install with --self <!-- id:st-lkk943 -->  
*Then* the install and clean commands are written again <!-- id:st-jfagq1 -->  
  *And* the generate skill is still in shop/.cursor <!-- id:st-je215a -->  
  *And* the record still lists it, so a clean removes it <!-- id:st-9gdj5q -->

## Story: Install The Latest Release <!-- id:st-gc36j5 -->

### Evidence

| Source | Note |
|--------|------|
| `scripts/install.py` `_install_from_latest` | "A checkout already at or past that release merges nothing and keeps its own commits" |
| `scripts/install.py` `_match_release_version` | "a local edit to the version line ... is put back to the release's" |
| bolt-16 | the defect the second scenario closes |
| `scripts/install_heavy_spec.py` | heavy tier, with real git |

#### Scenario: Put a locally edited version back to the release's <!-- id:sc-2sjpky -->

*Given* the checkout is at release v1.2.0 <!-- id:st-tphldv -->  
  *And* its pyproject.toml version line is edited to 9.9.9 and not committed <!-- id:st-5u5c8c -->  
*When* the Person installs from the latest release <!-- id:st-7ed9iw -->  
*Then* the version line reads 1.2.0 again <!-- id:st-ntxqo5 -->

#### Scenario: Keep a committed version that is past the release <!-- id:sc-lnz6s0 -->

*Given* the checkout is past release v1.2.0 <!-- id:st-dodv9h -->  
  *And* it has committed version 1.3.0 in pyproject.toml <!-- id:st-mulh31 -->  
*When* the Person installs from the latest release <!-- id:st-k3vdzd -->  
*Then* the version line still reads 1.3.0 <!-- id:st-um6kw9 -->  
  *And* pyproject.toml is not modified <!-- id:st-xgaewd -->

## Story: Publish Mods For Every Chat <!-- id:st-n6s9ne -->

### Evidence

| Source | Note |
|--------|------|
| bolt-12 | two installs at the same moment, from the main checkout and a ticket's worktree, both copy the mods into the one `claude-plugins` folder of the cdd home, and one fails with WinError 32 |
| `harness/mcp/claude_marketplace.py` `ClaudeMarketplace.publish_mods` | the owner of that folder: one install publishes into it at a time |
| `harness/mcp/cdd_home_heavy_spec.py` | heavy tier: four real processes publishing into one cdd home |
| commits b123d6925, fa6062c9b (2026-11-24) | a chat kept a queue bar with no Flush after the prompt queue mod gained one, as Claude Code loaded the mod from a copy in its own plugin cache; and a repin reached no chat while the settings named a lane's own folder |
| `harness/mcp/claude_plugins.py` `ClaudePlugins.install` | names the fixed folder `~/.cdd/chat-plugins/{name}` in `CLAUDE_CODE_PLUGIN_DIRS`, points it at the approved lane's published folder (a junction on Windows), and uninstalls every cached copy |
| `harness/installation/installer_heavy_spec.py` "installing a cdd plugin" | heavy tier: the fixed folder, a repin to another lane's folder, and the cached copies |
| `harness/mcp/cdd_home_lanes_heavy_spec.py` "that a dev-lane install installs its mods" | heavy tier: a dev-lane install loads the mods of the code the dev lane serves |

#### Scenario: Install from the main checkout and a ticket's worktree at the same moment <!-- id:sc-lihcjt -->

*Given* the stable lane serves the main checkout and the dev lane serves checkout-flow's worktree <!-- id:st-wm59gf -->  
*When* an install from each starts at the same moment <!-- id:st-kj9dcd -->  
*Then* both finish <!-- id:st-2via3s -->  
  *And* the cdd home's marketplace holds the board mod whole <!-- id:st-zsai5s -->

#### Scenario: Load each cdd plugin from the cdd home's fixed folder <!-- id:sc-cn9oiw -->

Built 2026-11-24 (commit fa6062c9b).

*Given* Claude Code's settings name no folder for the prompt queue mod <!-- id:st-6a5q4t -->  
*When* the Person installs CDD <!-- id:st-9sha83 -->  
*Then* `CLAUDE_CODE_PLUGIN_DIRS` names ~/.cdd/chat-plugins/prompt-queue once, beside the folders it named already <!-- id:st-gvjm4g -->  
  *And* that folder leads to the folder the approved lane publishes the prompt queue mod into <!-- id:st-70rztq -->  
  *And* the install says Claude must restart to load it <!-- id:st-gydwrp -->

#### Scenario: Follow the approved lane on a repin without changing the settings <!-- id:sc-5wduk6 -->

Built 2026-11-24 (commit fa6062c9b).

*Given* Claude Code loads the prompt queue mod from ~/.cdd/chat-plugins/prompt-queue, leading to the stable lane's folder <!-- id:st-azhpxc -->  
*When* the Person repins, approving the dev lane, which publishes the mod into ~/.cdd/dev/claude-plugins/prompt-queue <!-- id:st-ttc0cb -->  
*Then* ~/.cdd/chat-plugins/prompt-queue leads to the dev lane's folder <!-- id:st-0yq7p2 -->  
  *And* the settings are as they were <!-- id:st-bld6ui -->  
  *And* the install says the folder is watched, so a reload of the plugins loads the dev lane's mod in every chat <!-- id:st-k3ce7d -->

#### Scenario: Take away a cached copy of a cdd plugin <!-- id:sc-q8yyvn -->

Built 2026-11-24 (commit b123d6925).

*Given* Claude Code holds a cached copy of the prompt queue mod and of the board mod, installed from the cdd home's marketplace <!-- id:st-8xsfyx -->  
*When* the Person installs the prompt queue mod <!-- id:st-qji77j -->  
*Then* its cached copy is uninstalled and the board mod's copy is left alone <!-- id:st-ywjd7p -->  
  *And* the settings still name its fixed folder <!-- id:st-6olesr -->

#### Scenario: Load the mods of the code the dev lane serves <!-- id:sc-perjxq -->

Built 2026-11-24 (commit b123d6925).

*Given* the dev lane serves checkout-flow's worktree <!-- id:st-muvu5v -->  
*When* the Person installs from that worktree <!-- id:st-w1snst -->  
*Then* Claude Code is pointed at the board and prompt queue mods published from checkout-flow's worktree <!-- id:st-lmtb7l -->  
  *And* the stable lane's mods are left as the stable lane's code has them <!-- id:st-hibtm5 -->
