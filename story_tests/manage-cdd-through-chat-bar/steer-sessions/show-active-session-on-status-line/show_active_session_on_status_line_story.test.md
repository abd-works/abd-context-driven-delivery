---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Show Active Session On Status Line

### Evidence

| Source | Note |
|--------|------|
| `harness/chat-ui/pane/hooks/register.ts` `PromptHint` hook and `showStatus`, `chat-bar-client.ts` `statusLine` | observed in the code, 2026-11-23 |
| `.sessions/_backlog/chat-ui-defects.md` "The status line under the prompt went missing after a cdd reinstall" | reported 2026-11-13: gone after a repin, a restart and /reload-plugins |

#### Scenario: Name the repository, branch and folder under the prompt

*Given* checkout-flow is the active [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card), on branch checkout-flow of repository shop, working in C:/dev/shop-checkout-flow/src
*When* the chat draws the hint line under the prompt
*Then* after the engine's own hint the line shows shop\checkout-flow  C:/dev/shop-checkout-flow/src
  *And* the status line below the chat shows the same

#### Scenario: Leave the hint line as the engine wrote it with no active session

*Given* no [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) is active for the chat
*When* the chat draws the hint line under the prompt
*Then* the hint line holds only what the engine writes there

#### Scenario: Keep the status line while the board does not answer

*Given* the hint line shows shop\checkout-flow  C:/dev/shop-checkout-flow/src
  *But* the cdd server is restarting and does not answer the next board read
*When* the chat draws the hint line under the prompt
*Then* the hint line still shows shop\checkout-flow  C:/dev/shop-checkout-flow/src
  *And* the chat bar says the board did not load
