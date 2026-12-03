---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: See Work In Chat Bar <!-- id:ep-bz85zx -->

### Domain terms

- ++session card++ — the card the session name opens above the chat bar: the shown stage's fidelities under FIDELITY, each with its state, and the folders their practices write to.

## Story: Display Stage Strip <!-- id:st-7pl5a2 -->

### Evidence

| Source | Note |
|--------|------|
| `harness/chat-ui/pane/hooks/chat-bar/chat-bar-view.tsx` `LineView`, `FidelityColumnView` | observed in the code, 2026-11-23: the order of the line |
| `harness/chat-ui/pane/hooks/chat-bar/chat-bar-draw.test.ts` | the plugin test that plays Show why the bar did not draw |
| `.sessions/_backlog/chat-ui-defects.md` "No chat bar and no queue above the prompt after a dev lane repin and /reload-plugins" | reported 2026-11-19: no bar and no red line after a reload |

#### Scenario: Show the active session's stage strip on one line <!-- id:sc-eoi7q4 -->

*Given* checkout-flow is the active [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card), in Discovery <!-- id:st-ji3xy8 -->
*When* the Chat Bar draws above the prompt <!-- id:st-ii9xln -->
*Then* one line shows the stage icons, then the practice dots, the overlay and format chips, the action button, and the files, handoff and debug buttons <!-- id:st-d0c6s4 -->
  *And* at its right the line shows checkout-flow's name, the session buttons, the server health mark and the CDD version badge <!-- id:st-na6np7 -->

#### Scenario: Show only the session name, health and version with no active session <!-- id:sc-5g0t5z -->

*Given* no [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) is active for the chat <!-- id:st-4alaea -->
*When* the Chat Bar draws above the prompt <!-- id:st-w3riro -->
*Then* the line shows the session name, the server health mark and the CDD version badge <!-- id:st-ouppsn -->
  *And* it shows no stage icons, practice dots or action button <!-- id:st-jl8arg -->

#### Scenario: Show why the bar did not draw <!-- id:sc-1412gj -->

*Given* checkout-flow is the active [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) <!-- id:st-cfeh1y -->
  *But* the CDD version the bar stored cannot be read after a reload of the mod <!-- id:st-vzsqp7 -->
*When* the Chat Bar draws above the prompt <!-- id:st-s6zbm2 -->
*Then* the bar shows "chat bar failed to draw:" in red, with the reason the read gave, in place of the line <!-- id:st-cm5unm -->

## Story: Display Session Fidelity Dots <!-- id:st-f2icaw -->

### Evidence

| Source | Note |
|--------|------|
| `harness/chat-ui/pane/hooks/chat-bar/chat-bar-view.tsx` `PracticeDotView`, `fidelity-progress-client.ts` `PracticeDotClient` | observed in the code, 2026-11-23: one dot per practice, not per fidelity |

#### Scenario: Show one dot for each practice of the shown stage <!-- id:sc-p6nh6s -->

*Given* checkout-flow is the active [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card), in Discovery, with Stories and DDD turned on for its session <!-- id:st-qho7mq -->
  *And* its story-map is validated while its bounded-context is not generated <!-- id:st-0vwz4l -->
*When* the Chat Bar draws the practice dots <!-- id:st-cav7dr -->
*Then* a Stories square shows in Stories' colour, shaded as validated <!-- id:st-m52ac4 -->
  *And* a DDD square shows in DDD's colour, shaded as not generated <!-- id:st-uuqhd8 -->
  *And* hovering the Stories square shows story-map above it <!-- id:st-153suo -->

#### Scenario: Show a practice's violations beside its dot <!-- id:sc-lu6w8i -->

*Given* checkout-flow's story-map has 3 violations from its last validate <!-- id:st-et1qcc -->
*When* the Chat Bar draws the practice dots <!-- id:st-vuuubf -->
*Then* 3 shows in red beside the Stories square <!-- id:st-1zasb5 -->
*When* the Person opens the violations of the Stories practice <!-- id:st-efevoa -->
*Then* story-map's validation report opens <!-- id:st-e1fbj1 -->

#### Scenario: Draw a practice turned off faint, with no violations <!-- id:sc-770kih -->

*Given* checkout-flow's session has UX turned off <!-- id:st-xsctpf -->
  *And* its ia has 2 violations <!-- id:st-m800hu -->
*When* the Chat Bar draws the practice dots <!-- id:st-812c5c -->
*Then* the UX square is faint <!-- id:st-gmwciw -->
  *And* no violation count shows beside it <!-- id:st-0k0o7i -->

#### Scenario: Turn a practice on or off for the session <!-- id:sc-d4qkg8 -->

*Given* checkout-flow's session has DDD turned on <!-- id:st-tg0gii -->
*When* the Person turns DDD off from its dot <!-- id:st-cn65ge -->
*Then* checkout-flow's session holds DDD turned off <!-- id:st-eo7h7m -->
  *And* the DDD square is faint <!-- id:st-cf5hgv -->

#### Scenario: Say why a practice was not turned on or off <!-- id:sc-erql7p -->

*Given* the cdd server refuses to change checkout-flow's guidance selection <!-- id:st-4urc9p -->
*When* the Person turns DDD off from its dot <!-- id:st-en29rf -->
*Then* the failure line says "The ddd practice was not changed" with the server's reason and a Fix button <!-- id:st-jgje4d -->

## Story: Display Session Card <!-- id:st-gy69qq -->

### Evidence

| Source | Note |
|--------|------|
| `harness/chat-ui/pane/hooks/chat-bar/session-card-view.tsx` `FidelityCellView` | observed: one button holds the fidelity's coloured square and its name, and its press calls `toggleGuidance` for the fidelity's practice (`session.toggle_guidance`, part practice); the state after the name is plain text, and a button of its own only while the fidelity has violations, when its press opens the report. Settled 2026-11-22: the bar is right, and the scenario, which said the whole line picked the fidelity for the action button, was changed to match it |
| `harness/chat-ui/pane/test/move-work-forward-from-chat-bar/see-work-in-chat-bar/display-session-card/display_session_card_story.test.ts` (removed in 8c56ab052) | the stubbed story test these scenarios were written for; no test plays them now |

#### Scenario: List each folder once <!-- id:sc-4r2pqi -->

*Given* checkout-flow is in Discovery with its five practices all writing under harness <!-- id:st-plm2e4 -->  
*When* the Person opens the session card for checkout-flow <!-- id:st-4b9e6l -->  
*Then* harness is listed once, beside the first fidelity <!-- id:st-x0r5ri -->  
  *And* every fidelity of Discovery is still listed <!-- id:st-la454c -->

## Story: Show Active Session On Status Line <!-- id:st-55gqej -->

### Evidence

| Source | Note |
|--------|------|
| `harness/chat-ui/pane/hooks/register.ts` `PromptHint` hook and `showStatus`, `chat-bar-client.ts` `statusLine` | observed in the code, 2026-11-23 |
| `.sessions/_backlog/chat-ui-defects.md` "The status line under the prompt went missing after a cdd reinstall" | reported 2026-11-13: gone after a repin, a restart and /reload-plugins |

#### Scenario: Name the repository, branch and folder under the prompt <!-- id:sc-6owj6r -->

*Given* checkout-flow is the active [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card), on branch checkout-flow of repository shop, working in C:/dev/shop-checkout-flow/src <!-- id:st-rhamgp -->
*When* the chat draws the hint line under the prompt <!-- id:st-ufvsy9 -->
*Then* after the engine's own hint the line shows shop\checkout-flow  C:/dev/shop-checkout-flow/src <!-- id:st-813zfo -->
  *And* the status line below the chat shows the same <!-- id:st-u1zylx -->

#### Scenario: Leave the hint line as the engine wrote it with no active session <!-- id:sc-1knzt7 -->

*Given* no [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) is active for the chat <!-- id:st-2mcgzx -->
*When* the chat draws the hint line under the prompt <!-- id:st-x4785e -->
*Then* the hint line holds only what the engine writes there <!-- id:st-j67pnc -->

#### Scenario: Keep the status line while the board does not answer <!-- id:sc-2rf5ny -->

*Given* the hint line shows shop\checkout-flow  C:/dev/shop-checkout-flow/src <!-- id:st-yyox1x -->
  *But* the cdd server is restarting and does not answer the next board read <!-- id:st-pt6a5c -->
*When* the chat draws the hint line under the prompt <!-- id:st-jwtob9 -->
*Then* the hint line still shows shop\checkout-flow  C:/dev/shop-checkout-flow/src <!-- id:st-r25k7f -->
  *And* the chat bar says the board did not load <!-- id:st-9mvkf8 -->

## Story: Add Active Ticket To System Prompt <!-- id:st-kzktkr -->

#### Scenario: Name the active ticket and its next guidance in the system prompt <!-- id:sc-lysmww -->

*Given* checkout-flow, titled Checkout flow, is the active [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card), in Discovery, with stories-story-map next <!-- id:st-1tbcaq -->
*When* a chat with the cdd-board mod loaded composes its system prompt <!-- id:st-r402ge -->
*Then* the system prompt holds CDD session board: you are working on ticket checkout-flow (Checkout flow), in Discovery. Its next guidance is stories-story-map. <!-- id:st-2ds0yy -->
*And* it says each fidelity goes through generate, then validate <!-- id:st-ptpirp -->

#### Scenario: Say a done ticket waits for a person to move it <!-- id:sc-bkzwrt -->

*Given* the active [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) ready-to-move is in Discovery's Done with no next guidance <!-- id:st-lyu280 -->
*When* the chat composes its system prompt <!-- id:st-jogfw1 -->
*Then* the system prompt says Its stage is done and waits for a person to move it. <!-- id:st-rlppq7 -->

#### Scenario: Add nothing with no active ticket <!-- id:sc-gw4kk2 -->

*Given* no [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) is active <!-- id:st-9q6cej -->
*When* the chat composes its system prompt <!-- id:st-dfmuak -->
*Then* the system prompt holds no session board section <!-- id:st-vzr7u3 -->

#### Scenario: Name the ticket's text file in the system prompt <!-- id:sc-4e7ax7 -->

Intended (`.sessions/session-board/ticket-enhancements.md`, commit b08bfe47e: "A session's instructions refer to that file, so the board and the agent read the same text"); `Ticket.agent_context` does not name the file today.

*Given* checkout-flow is the active [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) <!-- id:st-nfydum -->
*And* its session folder holds checkout-flow.md <!-- id:st-lxy9ym -->
*When* the chat composes its system prompt <!-- id:st-htcpqg -->

```realization
checkout-flow.agent_context
  -> self.session.text_file
  <- the system prompt section naming .sessions/checkout-flow/checkout-flow.md
```

*Then* the system prompt names .sessions/checkout-flow/checkout-flow.md as the ticket's text <!-- id:st-iy6zyd -->
