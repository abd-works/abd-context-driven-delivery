---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: See Work In Chat Bar

### Domain terms

- ++session card++ — the card the session name opens above the chat bar: the shown stage's fidelities under FIDELITY, each with its state, and the folders their practices write to.

## Story: Display Stage Strip

### Evidence

| Source | Note |
|--------|------|
| `harness/chat-ui/pane/hooks/chat-bar/chat-bar-view.tsx` `LineView`, `FidelityColumnView` | observed in the code, 2026-11-23: the order of the line |
| `harness/chat-ui/pane/hooks/chat-bar/chat-bar-draw.test.ts` | the plugin test that plays Show why the bar did not draw |
| `.sessions/_backlog/chat-ui-defects.md` "No chat bar and no queue above the prompt after a dev lane repin and /reload-plugins" | reported 2026-11-19: no bar and no red line after a reload |

#### Scenario: Show the active session's stage strip on one line

*Given* checkout-flow is the active [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card), in Discovery
*When* the Chat Bar draws above the prompt
*Then* one line shows the stage icons, then the practice dots, the overlay and format chips, the action button, and the files, handoff and debug buttons
  *And* at its right the line shows checkout-flow's name, the session buttons, the server health mark and the CDD version badge

#### Scenario: Show only the session name, health and version with no active session

*Given* no [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) is active for the chat
*When* the Chat Bar draws above the prompt
*Then* the line shows the session name, the server health mark and the CDD version badge
  *And* it shows no stage icons, practice dots or action button

#### Scenario: Show why the bar did not draw

*Given* checkout-flow is the active [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card)
  *But* the CDD version the bar stored cannot be read after a reload of the mod
*When* the Chat Bar draws above the prompt
*Then* the bar shows "chat bar failed to draw:" in red, with the reason the read gave, in place of the line

## Story: Display Session Card

### Evidence

| Source | Note |
|--------|------|
| `harness/chat-ui/pane/hooks/chat-bar/session-card-view.tsx` `FidelityCellView` | observed: one button holds the fidelity's coloured square and its name, and its press calls `toggleGuidance` for the fidelity's practice (`session.toggle_guidance`, part practice); the state after the name is plain text, and a button of its own only while the fidelity has violations, when its press opens the report. Settled 2026-11-22: the bar is right, and the scenario, which said the whole line picked the fidelity for the action button, was changed to match it |
| `harness/chat-ui/pane/test/move-work-forward-from-chat-bar/see-work-in-chat-bar/display-session-card/display_session_card_story.test.ts` (removed in 8c56ab052) | the stubbed story test these scenarios were written for; no test plays them now |

#### Scenario: List each folder once

*Given* checkout-flow is in Discovery with its five practices all writing under harness  
*When* the Person opens the session card for checkout-flow  
*Then* harness is listed once, beside the first fidelity  
  *And* every fidelity of Discovery is still listed
