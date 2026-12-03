---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Check CDD Server And Apps In Chat Bar <!-- id:ep-07i9db -->

> Evidence: recovered on 2026-11-16 from the chat bar's TypeScript story tests, removed with the chat bar's stubbed
> tests in 8c56ab052 and 5a851e2e5, each scenario's steps as those tests wrote them. Display CDD Version Badge, Set Next
> CDD Version, Update CDD From Chat Bar and Restart Parts From Chat Bar never had a story test, so they have no
> scenarios here yet.

## Story: Display Server Health Mark <!-- id:st-lxyxgi -->

### Evidence

| Source | Note |
|--------|------|
| `harness/chat-ui/pane/test/move-work-forward-from-chat-bar/check-cdd-server-health/display-server-health-mark/display_server_health_mark_story.test.ts` (removed) | the story test these scenarios were recovered from |
| Show the connected mark | observed: pane/hooks/health/server-health-view.tsx draws ✓ for connected; pane/hooks/chat-bar/chat-bar-view.tsx `LineView` draws the session's name, its buttons, the health mark, then the version badge. Settled 2026-11-22: the bar is right, and the three marks' scenarios were changed from left of the name to match it |
| Show the disconnected mark | observed: server-health-view.tsx draws ✕ in the error colour for disconnected |
| Show the tools missing mark | observed: server-health-view.tsx draws ! in the warning colour for tools-missing |

#### Scenario: Show the connected mark <!-- id:sc-fyf5gx -->

*Given* cdd answers server-health.report with 116 tools loaded <!-- id:st-b5wluz -->  
*When* the Chat Bar draws the active session checkout-flow <!-- id:st-8m6xl8 -->  
*Then* a green ✓ sits right of checkout-flow and its buttons, before the version <!-- id:st-cct4ek -->

#### Scenario: Show the disconnected mark <!-- id:sc-u3yb02 -->

*Given* checkout-flow is the active session <!-- id:st-ddhqjr -->  
*When* plugin:cdd:cdd stops answering and the Chat Bar draws again <!-- id:st-rzbiki -->  
*Then* a red ✕ sits right of checkout-flow and its buttons, before the version <!-- id:st-rp61gw -->

#### Scenario: Show the tools missing mark <!-- id:sc-4o9mcn -->

*Given* cdd is connected with 40 tools loaded <!-- id:st-abtik7 -->  
  *But* server-health.report is not one of them <!-- id:st-ztonfg -->  
*When* the Chat Bar draws <!-- id:st-3kute8 -->  
*Then* an amber ! sits right of checkout-flow and its buttons, before the version <!-- id:st-8xm1z4 -->

## Story: Open Server Health Panel <!-- id:st-cr50ph -->

### Evidence

| Source | Note |
|--------|------|
| `harness/chat-ui/pane/test/move-work-forward-from-chat-bar/check-cdd-server-health/open-server-health-panel/open_server_health_panel_story.test.ts` (removed) | the story test these scenarios were recovered from |
| Show every part running on one line | observed: server-health-view.tsx `ServerHealthIconsView` draws one icon for each part server-health-wording.ts `partsOf` answers: the MCP host, then each app the health report names, then a scheduled test run or screen review when the report holds one. An icon's tip reads the part's name and state (`tooltipOf`): the MCP host's holds the tool count, an app's the port it runs on. Settled 2026-11-22: the bar is right, and the scenario was changed to match it; there is no Tools part and no Hook server part |
| Pin the panel open | requested: the health mark opens only with the session card |
| Say what is wrong when cdd is down | observed: server-health-view.tsx headlineOf and the Details, Run install, Reconnect buttons |

#### Scenario: Show every part running on one line <!-- id:sc-358k9d -->

*Given* cdd is connected with 116 tools loaded, and its health report names the apps Graph, Files, Kanban and Story UI, each running <!-- id:st-ezdyki -->  
*When* the Person opens the server health panel <!-- id:st-p0f2l3 -->  
*Then* the session card opens with one line of icons at its top right: the MCP host, Graph, Files, Kanban and Story UI, each green <!-- id:st-rj0d1m -->  
  *And* the line writes no name, tool count or port beside an icon <!-- id:st-k9yztg -->  
  *And* hovering the MCP host's icon shows MCP host: running with 116 tools <!-- id:st-nx7i13 -->  
  *And* hovering Kanban's icon shows its name and the port it runs on, Kanban: running :8778 <!-- id:st-cqkin1 -->  
  *And* no Tools part and no Hook server part shows <!-- id:st-uyge3h -->  

#### Scenario: Pin the panel open <!-- id:sc-1b9jco -->

*Given* cdd is connected and checkout-flow is the active session <!-- id:st-7287zg -->  
*When* the Person presses the server health mark <!-- id:st-ie2ft8 -->  
*Then* the session card and its panel stay open after the pointer leaves the mark <!-- id:st-3dlu00 -->

#### Scenario: Say what is wrong when cdd is down <!-- id:sc-33q4cm -->

*Given* plugin:cdd:cdd does not answer <!-- id:st-nshpfh -->  
*When* the Person opens the server health panel <!-- id:st-wknva6 -->  
*Then* the headline reads Disconnected, plugin:cdd:cdd stopped. <!-- id:st-v6g0v0 -->  
  *And* Details, Run install and Reconnect are offered <!-- id:st-a7olv6 -->

## Story: Reconnect CDD Server <!-- id:st-t94skn -->

### Evidence

| Source | Note |
|--------|------|
| `harness/chat-ui/pane/test/move-work-forward-from-chat-bar/check-cdd-server-health/reconnect-cdd-server/reconnect_cdd_server_story.test.ts` (removed) | the story test these scenarios were recovered from |
| Reconnect and read the session again | observed: server-health-client.ts reconnect; onRestored reads the active session again |
| Stop after three tries | observed: server-health-client.ts RECONNECT_TRIES is 3 |

#### Scenario: Reconnect and read the session again <!-- id:sc-epsb8l -->

*Given* the server health panel says Disconnected <!-- id:st-chazw3 -->  
*When* the Person reconnects cdd <!-- id:st-8mccld -->  
*Then* the mark shows ⟳ and the headline reads Reconnecting, Try 1 of 3. <!-- id:st-qoowp9 -->  
  *And* once cdd answers, the mark shows ✓ and the Chat Bar shows checkout-flow again, as in Display Stage Strip <!-- id:st-crnggl -->

#### Scenario: Stop after three tries <!-- id:sc-ifcvpn -->

*Given* the server health panel says Disconnected <!-- id:st-4go4zg -->  
*When* the Person reconnects cdd and it does not answer three times <!-- id:st-fe4hy6 -->  
*Then* after Try 3 of 3 the headline reads Disconnected again <!-- id:st-xoxdtw -->  
  *And* Reconnect and Run install are still offered <!-- id:st-3yo29b -->

## Story: Reinstall CDD Tools <!-- id:st-swsveo -->

### Evidence

| Source | Note |
|--------|------|
| `harness/chat-ui/pane/test/move-work-forward-from-chat-bar/check-cdd-server-health/reinstall-cdd-tools/reinstall_cdd_tools_story.test.ts` (removed) | the story test these scenarios were recovered from |
| Install the missing tools | observed: server-health-client.ts runInstall runs the installer from the mod, because the MCP host may be what is broken |
| Show why the install failed | observed: server-health-client.ts keeps the installer's last lines when the install fails; server-health-view.tsx detailsOf |

#### Scenario: Install the missing tools <!-- id:sc-yxdb8p -->

*Given* cdd is connected with 40 tools loaded, server-health.report not one of them <!-- id:st-dlm65x -->  
  *And* the server health panel is open <!-- id:st-6nuj29 -->  
*When* the Person runs the install <!-- id:st-5sxrtf -->  
*Then* the panel says Installed. Open a new session to pick it up. <!-- id:st-9o6ev6 -->  
  *And* the installer that ran is scripts/install.py --ide Claude <!-- id:st-885qsc -->

#### Scenario: Show why the install failed <!-- id:sc-z1ry9a -->

*Given* the server health panel says Disconnected <!-- id:st-zpt5fd -->  
*When* the Person runs the install and the installer exits with an error <!-- id:st-uf12wk -->  
*Then* the panel says Install failed. See the error in Details. <!-- id:st-67z7ry -->  
*When* the Person opens Details <!-- id:st-ipdbby -->  
*Then* Details shows the tool server-health.report, the installer's error, the server plugin:cdd:cdd and the fix Press Reconnect. If that fails, press Run install. <!-- id:st-6gbcqe -->

## Story: Create Git Repository First <!-- id:st-2435nw -->

### Evidence

| Source | Note |
|--------|------|
| `space/repo/new_repository.py` `NewRepository.make_from_folder` | the first commit "holds the folder's own files and not CDD's install or its sessions' working files" |
| `.sessions/release-1-2-fixes/exploratory-testing/defects/bolt-05-make-repository-ignores-the-persons-own-files.md` | the defect the second scenario closes |
| `space/repo/new_repository_spec.py` | unit tier: the patterns written into `.gitignore` |
| `space/repo/new_repository_heavy_spec.py` | heavy tier, with real git |
| `.sessions/release-1-2-fixes/exploratory-testing/defects/bolt-08-question-make-repository-in-a-subfolder-nests-a-repository.md` | the person's answer: a folder inside another repository is refused |
| `.sessions/release-1-2-fixes/exploratory-testing/defects/bolt-09-question-make-repository-on-a-missing-folder-raises-file-not-found.md` | the person's answer: a folder not there yet is made first |

#### Scenario: Make a plain folder a repository <!-- id:sc-wjviqc -->

*Given* the plain folder shop holds notes.md, CDD installed into .claude, and the main session's log <!-- id:st-32jgr2 -->  
*When* the Person creates the git repository <!-- id:st-hdppb8 -->  
*Then* shop is a repository on main <!-- id:st-66gy41 -->  
  *And* its first commit holds .gitignore, README.md and notes.md <!-- id:st-irhcf4 -->  
  *And* .claude and the session's log are ignored <!-- id:st-wvqbzm -->

#### Scenario: Commit the folder's own files that the CDD checkout would ignore <!-- id:sc-cfrjeb -->

*Given* the plain folder shop holds pages/_app.tsx, _config.yml, conf/settings.yaml, sandbox/try.py and count_all.py <!-- id:st-5x06r1 -->  
*When* the Person creates the git repository <!-- id:st-ic4by2 -->  
*Then* its first commit holds each of those files <!-- id:st-mfklhy -->  
  *And* its .gitignore lists only what CDD writes into a project <!-- id:st-h8z1rk -->

#### Scenario: Refuse a folder inside another repository <!-- id:sc-g0oulx -->

*Given* shop is a repository <!-- id:st-tjl5oc -->  
  *And* its folder sub/inner holds a.txt and is no repository of its own <!-- id:st-heuvsz -->  
*When* the Person creates the git repository in sub/inner <!-- id:st-vs72gq -->  
*Then* it is refused, naming sub/inner and the repository shop <!-- id:st-5dsprt -->  
  *And* sub/inner is given no .gitignore and no repository <!-- id:st-7dfkqc -->  
  *And* shop can still commit sub/inner/a.txt <!-- id:st-buwdhm -->

#### Scenario: Make a folder that is not there yet <!-- id:sc-jblkiy -->

*Given* the folder brand-new does not exist <!-- id:st-y3r4cb -->  
*When* the Person creates the git repository in brand-new <!-- id:st-v4mgan -->  
*Then* brand-new is made, a repository on main <!-- id:st-6o4kjd -->  
  *And* its first commit holds .gitignore and README.md <!-- id:st-s5w10v -->

## Story: Open App From Health Panel <!-- id:st-m8m26n -->

### Evidence

| Source | Note |
|--------|------|
| `harness/chat-ui/pane/test/move-work-forward-from-chat-bar/check-cdd-server-health/open-app-from-health-panel/open_app_from_health_panel_story.test.ts` (removed) | the story test these scenarios were recovered from |

#### Scenario: Open the Kanban app while it runs <!-- id:sc-nqr4zt -->

*Given* the Kanban app is running on port 8778 <!-- id:st-8vich1 -->  
*When* the Person presses the Kanban app on the server health panel <!-- id:st-3x0hja -->  
*Then* the board page for this repository opens in the browser pane <!-- id:st-huski3 -->  
  *And* nothing was started <!-- id:st-in2wec -->

#### Scenario: Start the Kanban app, then open it, when it is not running <!-- id:sc-xdodd0 -->

*Given* the Kanban app is not running, and cdd says where it answers <!-- id:st-gbpikf -->  
*When* the Person presses the Kanban app on the server health panel <!-- id:st-br76n5 -->  
*Then* the board server starts from the repository's own folder <!-- id:st-p3rwgs -->  
  *And* once it answers, the board page opens in the browser pane <!-- id:st-jdpvs8 -->

#### Scenario: Open an app named in any case <!-- id:sc-0g6vxj -->

Requested 2026-11-16: a chat asked to open the app "files" and was refused, since no app is registered as files; the registered app is Files.

*Given* the apps registered are Graph, Files, Kanban and Story UI <!-- id:st-87s28s -->  
*When* a chat opens the app "files", "FILES" or " story ui " <!-- id:st-eq421m -->  
*Then* the registered app of that name opens, Files or Story UI, whatever the case of its letters or the spaces around it <!-- id:st-58su9e -->  
  *And* a name no app is registered as, such as "Nowhere", is still refused, naming the apps there are <!-- id:st-7zf96q -->

#### Scenario: Open the Graph app while it runs <!-- id:sc-9eg7ki -->

*Given* the Graph app is running on port 5173 <!-- id:st-azdie2 -->  
*When* the Person presses the Graph app on the server health panel <!-- id:st-giphx5 -->  
*Then* the Graph app opens in the browser pane, and no start script runs <!-- id:st-aytotw -->  
  *And* the browser pane is shown beside the chat <!-- id:st-dg93j3 -->

#### Scenario: Start the Graph app, then open it, when it is not running <!-- id:sc-e7mela -->

*Given* the Graph app is not running <!-- id:st-hj23v8 -->  
*When* the Person presses the Graph app on the server health panel <!-- id:st-a6rbrv -->  
*Then* its web server and its app start, with the repository's Python, in that order <!-- id:st-s4y5d9 -->  
  *And* the Graph app opens where its start script says it answers <!-- id:st-64zka7 -->  
  *And* the Person is told it is starting <!-- id:st-pe4be8 -->

## Story: Open App On The Chat's Session And Lane <!-- id:st-fho440 -->

#### Scenario: Open an app from a ticket's worktree on the dev lane <!-- id:sc-goc7nq -->

Requested 2026-11-16: a chat in file-manager's worktree opened the Files page naming the main checkout, so its calls ran on the stable lane's older code and the page stopped on a file without callouts.

*Given* the chat works in the ticket file-manager's worktree, C:\dev\abd-cdd-file-manager, which the dev lane serves <!-- id:st-a87pxu -->  
*When* the Person opens the Files app from the chat bar <!-- id:st-zua60i -->  
*Then* the Files page's link names the worktree C:\dev\abd-cdd-file-manager as its project, not the main checkout C:\dev\abd-context-driven-delivery <!-- id:st-kgd4a0 -->  
  *And* every call the page makes is answered by the dev lane's server, on the ticket's code <!-- id:st-wrqhi0 -->

#### Scenario: Open an app from the main checkout on the stable lane <!-- id:sc-2qqt7w -->

*Given* the chat works in the main checkout, C:\dev\abd-context-driven-delivery <!-- id:st-0kv9cw -->  
*When* the Person opens the Files app from the chat bar <!-- id:st-1gei88 -->  
*Then* the Files page's link names the main checkout as its project <!-- id:st-2wi7w2 -->  
  *And* every call the page makes is answered by the stable lane's server <!-- id:st-m3h9u9 -->

#### Scenario: Open the Kanban app on the chat’s ticket <!-- id:sc-x4v6x1 -->

*Given* the Kanban app is running, and the chat works on ticket pet-visits <!-- id:st-l0boah -->  
*When* the Person presses the Kanban app on the server health panel <!-- id:st-51mm89 -->  
*Then* the board page opens with the chat's ticket selected <!-- id:st-uxavd4 -->

#### Scenario: Open the Graph app on the chat’s session path <!-- id:sc-s515gu -->

*Given* the Graph app is running, and the chat works on ticket pet-visits, whose session works in harness/graph <!-- id:st-e2hbgq -->  
*When* the Person presses the Graph app on the server health panel <!-- id:st-zg8xdg -->  
*Then* the Graph app opens on the session's path <!-- id:st-kcp324 -->

## Story: Say Why App Did Not Open <!-- id:st-a49ic9 -->

#### Scenario: Say why the Graph app did not start <!-- id:sc-yuagej -->

*Given* the Graph app is not running, and its app server does not come up <!-- id:st-mpj50f -->  
*When* the Person presses the Graph app on the server health panel <!-- id:st-aha265 -->  
*Then* nothing opens, and the Person is told which script failed and where its log is <!-- id:st-ndjty8 -->

#### Scenario: Say why the app did not open when the chat has no browser pane <!-- id:sc-4mzqx2 -->

*Given* the Graph app is running, and the chat has no browser pane, as in a terminal <!-- id:st-mf3olh -->  
*When* the Person presses the Graph app on the server health panel <!-- id:st-48d9ys -->  
*Then* nothing opens anywhere else <!-- id:st-am75l2 -->  
  *And* the Person is told where the app is and why it did not open <!-- id:st-dw22dk -->

#### Scenario: Say why the app did not open when its page does not load in the pane <!-- id:sc-fnz05s -->

*Given* the Graph app is running, but its page does not load in the browser pane <!-- id:st-78x9b9 -->  
*When* the Person presses the Graph app on the server health panel <!-- id:st-9jqqvr -->  
*Then* the Person is told the page did not load, in the pane's own words <!-- id:st-q385he -->
