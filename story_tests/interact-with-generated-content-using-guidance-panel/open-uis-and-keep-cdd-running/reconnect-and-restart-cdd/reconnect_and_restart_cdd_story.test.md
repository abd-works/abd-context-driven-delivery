---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Reconnect And Restart CDD

### Domain terms

- ++cdd server++ — the one `cdd` MCP server every chat on the repository reaches CDD through, shown as plugin:cdd:cdd; it runs the code of the checkout it serves.
- ++server health panel++ — the panel the health mark opens, whose headline says what is wrong while something is, with Details, Run install, Install latest version and Reconnect (`harness/chat-ui/pane/hooks/health/server-health-view.tsx`); Install latest version is Intended (the person, 2026-12-10, "we need install latest version on the panel as well").
- ++reconnect++ — try the cdd server again, up to three times two seconds apart, then read the active session again (`server-health-client.ts` `reconnect`, `RECONNECT_TRIES`).
- ++restart++ — start the cdd server again on the code in the checkout it serves, so a Python edit takes effect without an install; it answers the tools it loaded and each toolset it left out with its reason (`cdd.restart`, `chat-bar-client.ts` `restartServer`).
- ++reload everything++ — one press that brings every part to the new code: the cdd server, the board server and the plugins of every open chat, with the skills, rules and commands installed again.

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md`, Reconnect And Restart CDD | Replaces Reconnect CDD Server, Restart Parts From Chat Bar, Reconnect CDD Server From Board and Reload Everything With One Button; their scenarios move here (2026-12-07) |
| `check_cdd_server_and_apps_in_chat_bar_story.test.md`, Reconnect CDD Server | the scenarios Reconnect and read the session again and Stop after three tries, carried over; Observed in `server-health-client.ts` `reconnect`, `RECONNECT_TRIES` is 3 |
| Restart Parts From Chat Bar (map at 5a3313a68^) | Partly built (checked 2026-12-06): the chat bar restarts the cdd server; restart buttons for the other parts are missing |
| `harness/chat-ui/pane/hooks/chat-bar/chat-bar-client.ts` `restartServer` | Observed: the toast, the tool count, the toolsets left out shown as a failure, and a restart that fails shown as one |
| Reconnect CDD Server From Board (map at 5a3313a68^) | Partly built: the board reads itself again while cdd is down; a Reconnect button on the board is missing, which this story's panel gives every window |
| Reload Everything With One Button (map at 5a3313a68^) | Intended (`.sessions/_backlog/guard-work-and-recover-fast.md`, "one button reloads plugins mcp everything"); built: Update restarts the cdd and board servers; missing: reloading the plugins in every open chat and installing the skills, rules and commands again from one press |

#### Scenario: Reconnect and read the session again

*Given* the ++server health panel++ says Disconnected  
*When* the Person reconnects cdd  
*Then* the health mark shows ⟳ and the headline reads Reconnecting, Try 1 of 3.  
  *And* once the ++cdd server++ answers, the mark shows ✓ and the chat bar shows the session checkout-flow again

#### Scenario: Stop after three tries

*Given* the ++server health panel++ says Disconnected  
*When* the Person reconnects cdd and the ++cdd server++ does not answer three times  
*Then* after Try 3 of 3 the headline reads Disconnected again  
  *And* Reconnect, Run install and Install latest version are still offered

#### Scenario: Install the latest version from the server health panel

*Given* the ++server health panel++ says Disconnected  
  *And* the chat runs CDD v0.1 while the latest release on origin is v0.2  
*When* the Person installs the latest version from the server health panel and confirms Update and reinstall  
*Then* the prompt box holds `/harness:installation:install-latest` for the Person to send, as the version badge's update does (Update CDD)

#### Scenario: Restart the cdd server on the checkout's code

*Given* the ++cdd server++ serves the checkout `C:\dev\abd-context-driven-delivery`, whose Python was edited since the server started  
*When* the Person restarts the cdd server  
*Then* a toast says Restarting the cdd server…  
  *And* once it is back a toast says cdd server restarted with 116 tools  
  *And* the chat bar reads the session again from the restarted server

#### Scenario: Name each toolset the restart left out

*Given* the checkout's `space/kanban/ticket.py` was left half edited, so its toolset does not load  
*When* the Person restarts the cdd server  
*Then* the failure icon shows the failure "The cdd server restarted with 112 tools, leaving out what did not load: ticket.activate: SyntaxError in ticket.py", with the context "Restart on the chat bar, calling cdd.restart"

#### Scenario: Say why the cdd server did not restart

*Given* the ++cdd server++ does not answer  
*When* the Person restarts the cdd server  
*Then* the failure icon shows the failure "The cdd server did not restart", with the reason the call gave and the context "Restart on the chat bar, calling cdd.restart"

#### Scenario: Reload every part with one press

*Given* lens-chat and atlas-chat are open on the repository, each with the cdd plugin loaded from the commit before the latest pull  
*When* the Person reloads everything  
*Then* the ++cdd server++ and the Graph app's server restart on the new code  
  *And* lens-chat and atlas-chat each reload their plugins  
  *And* the skills, rules and commands are installed again from the checkout

#### Scenario: Start the Graph app's server again after an install stops it

> `python scripts/install.py --restart-everything` stops every app's server so the install can replace the code it serves. A board a person started by hand had nobody to start it again, so its page stayed with no columns until someone did. The install now starts again each server it stopped, once it has installed (`Apps.stop_servers`, `StoppedAppServers.start_again` in `harness/apps/app.py`), from the code its lane's cdd server serves.

*Given* the Graph app is open on its server
*When* an install with --restart-everything stops the Graph app's server
*Then* the install starts the Graph app's server again once it has installed
*And* the Graph app shows the session's panes again
