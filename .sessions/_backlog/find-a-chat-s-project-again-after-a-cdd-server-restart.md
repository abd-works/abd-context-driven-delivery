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

## Root cause (pml-web chat 8cc00724, 2026-11-30)

- **The server's wrong answer did not last.** `ticket.overlay_choices` on port 47800 now answers [pml_lern_domain_driven] for that chat, whatever chat_folder is sent. Just after install-latest restarted the server, it answered for the wrong project and gave CDD's built-in patterns.
- **The chat bar kept that wrong answer for good.** `loadOverlayChoices` in `harness/chat-ui/pane/hooks/chat-bar/overlay-choices-client.ts` returned early whenever the kept list was for the same session. The `overlayChoices` atom outlives /reload-plugins, so the list was never read again. **Fixed:** the bar now reads the list once after each load of the mod. Test: `overlay-choices-reload.test.ts`.
- **Still open, the person's direction:** "should be set on session open and held in memory". Name a chat's project once, when its session opens. Hold it for the chat, and read every chat-scoped answer (overlay choices, guidance selection, session commands) from that project. Stop guessing it on each call from chat_folder, the connection, the transcript or open-sessions.json. Today the stable lane still builds that chat's session commands with `C:/dev/paradise-mobile/pml-web` paths while the chat works in the worktree `C:\dev\paradise-mobile\pml-w-domain-objects-stop-call`.
