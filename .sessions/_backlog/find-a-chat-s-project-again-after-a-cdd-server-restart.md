# Find a chat's project again after a cdd server restart

Reported from pml-web chat 8cc00724, in worktree `C:\dev\paradise-mobile\pml-w-domain-objects-stop-call`.

**Seen:** install-latest restarted the stable cdd server (port 47800, `~/.cdd/runtime` at 3df2c95bb). After that, the chat bar's pattern list showed CDD's built-in patterns (cdd_claude_mod, cdd_web_domain_access, lern_domain_driven, mern_domain_driven, oss_portal_domain_driven). It did not show the project's own guideline pml_lern_domain_driven, although `.context/config.json` lists it with guidelines_folder "guidelines" and `guidelines/pml_lern_domain_driven/` exists. Before the restart the plugin's tools included pml-lern-domain-driven. /reload-plugins did not bring it back.

**What the records show:**
1. `~/.cdd/server.log` repeats `ProjectNotNamed` from `chat.check_in`: the server finds no folder for the chat in its Claude Code process, in its transcript, or in an X-CDD-Project header. So the stable lane falls back to the checkout (project == repo), which serves every shipped pattern and no project guideline.
2. The stable `~/.cdd/open-sessions.json` has no entry for chat 8cc00724. The dev lane's `~/.cdd/dev/open-sessions.json` maps it to `C:\dev\paradise-mobile\pml-web`, which is the main checkout, not the worktree the chat runs in.
3. The stable server forwards calls to the dev lane and fails with `LaneUnreachable`: port 47801 did not answer (`WinError 10054`).

**Expected:**
- After a server restart, the chat's project is found again from its connection, its transcript, or the open-sessions record of the right worktree. A record must name the worktree the chat runs in, not the main checkout.
- When the project cannot be found, the chat bar says so and names the problem. It must not quietly show the checkout's patterns.

**Specs:**
- A restart keeps a chat's project, so its tool list still holds the project's own guidelines.
- The open-sessions record names the chat's worktree.
- A chat whose project cannot be named gets a stated refusal or warning, not the checkout's patterns.
- Forwarding to an unreachable lane reports the failure instead of serving the fallback.

**Seen again, in CDD's own chat 73d09a40:** this chat began in worktree `nostalgic-mclaren-b1ae7c`, which was then removed. Afterwards `backlog-item.create` answered success twice but wrote each item into the removed worktree's folder, recreating it, and committed and pushed nothing. So the server still named the gone worktree as the chat's project. A project folder that is no longer a git checkout should be refused, not written into.
