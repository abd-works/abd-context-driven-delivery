---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Open Failure From Its Icon

### Domain terms

- ++failure++ — something a person ran that did not work: what failed with the reason it gave, and the context it failed in (`tools/error_display/failure.py` *Failure*); the chat bar holds one at a time.
- ++failure icon++ — the failure as one icon in the chat bar's status row, coloured as its fix stands (Show Failure Icon In Status Row).
- ++failure message++ — the failure shown whole beside the panes: its words, its context, the stage of its fix and its root cause once found, Fix and ✕ (`harness/chat-ui/pane/hooks/error-display/failure-view.tsx` *FailureView*).
- ++fix stage++ — how far the chat has come fixing the failure: fixing, then fixed, reload or reinstall, each said in words (`failure-client.ts` `FIX_STAGES_SAID`).

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md`, Open Failure From Its Icon | Requested 2026-12-08, "clicking shows the message": the whole message above the bar, with its context, the stage of its fix and its root cause, Fix and ✕; pressing it again closes it |
| `harness/chat-ui/pane/hooks/error-display/failure-icon.test.tsx` | Observed (`claude plugin test`): Open the failure's message from its icon; Close the failure's message from its icon; A newer failure shows closed, as its icon alone, after an older one was opened; Open a new failure's message from its icon while it pulses |
| `harness/chat-ui/pane/hooks/error-display/failure-client.ts` `toggleFailure`, `openedFailure` | the opened failure is kept by its words, so a newer failure shows closed |

#### Scenario: Open the failure dashboard from the failure icon

*Given* the chat bar holds the ++failure++ "The Story UI did not open" with the context "Pressing the Story UI on the health panel"  
  *But* nobody has sent it to the chat to be fixed  
*When* the Person opens the ++failure dashboard++ from its ++failure icon++  
*Then* the ++failure dashboard++ opens on the right, listing every failure the chat bar holds, one row each, the most recent on top  
  *And* the failure's row shows the red ▲ raised icon and the failure's full text "The Story UI did not open"  
  *And* the row shows the context "Pressing the Story UI on the health panel" beneath it  
  *And* the row's status says not sent, and the row offers Send

#### Scenario: A failure the chat is fixing shows its root cause in its row

*Given* the chat bar holds the ++failure++ "The Story UI did not open" with the context "Pressing the Story UI on the health panel"  
  *And* the chat reports the ++fix stage++ fixing, with the root cause "the Story UI's start script names a port another app holds"  
*When* the Person opens the ++failure dashboard++ from its ++failure icon++  
*Then* the failure's row in the ++failure dashboard++ shows the yellow ⋯ fixing icon and the failure's full text "The Story UI did not open"  
  *And* the row's status says The chat is fixing this.  
  *And* the row shows Root cause: the Story UI's start script names a port another app holds, and the context "Pressing the Story UI on the health panel"  
  *But* the row does not offer Send, since the failure was sent to the chat

#### Scenario: Close the failure dashboard from its icon

*Given* the ++failure dashboard++ is open on the right, listing "The Story UI did not open"  
*When* the Person closes the ++failure dashboard++ from the ++failure icon++  
*Then* the failure dashboard no longer shows  
  *And* the failure icon still shows in red, with no words beside it

#### Scenario: A newer failure goes on top of the failure dashboard

*Given* the chat bar holds the ++failure++ "The Story UI did not open", not sent to the chat  
*When* the Person opens the File Explorer and it fails with the failure "The File Explorer did not load", with the context "Reading the File Explorer"  
*Then* the ++failure icon++ shows red, with no words beside it  
  *And* no ++failure dashboard++ opens until the Person opens it
*When* the Person opens the ++failure dashboard++ from its ++failure icon++
*Then* the top row of the ++failure dashboard++ shows the red ▲ raised icon and the full text "The File Explorer did not load", with the context "Reading the File Explorer"  
  *And* the row below it shows the red ▲ raised icon and "The Story UI did not open"

#### Scenario: A new failure goes on top of the open failure dashboard

*Given* the ++failure dashboard++ is open on the right, listing "The Story UI did not open"
*When* the Person opens the File Explorer and it fails with the failure "The File Explorer did not load", with the context "Reading the File Explorer"
*Then* the ++failure dashboard++ stays open, its top row showing the red ▲ raised icon and the full text "The File Explorer did not load", with the context "Reading the File Explorer"  
  *And* the row below it shows "The Story UI did not open"  
  *And* the ++failure icon++ pulses in red

#### Scenario: Open the failure dashboard while its icon pulses

*Given* the Person sent "The Story UI did not open" to the chat from its row and the chat did not take the prompt  
  *And* the ++failure icon++ pulses with the new failure "The fix did not reach the chat"  
*When* the Person opens the ++failure dashboard++ from its ++failure icon++  
*Then* the top row of the ++failure dashboard++ shows the red ▲ raised icon and the full text "The fix did not reach the chat"  
  *And* the row below it shows "The Story UI did not open"

#### Scenario: Send a failure to the chat from its row

*Given* the ++failure dashboard++ is open, listing "The Story UI did not open" with the context "Pressing the Story UI on the health panel"  
  *And* its row shows the red ▲ raised icon, its status says not sent, and the row offers Send
*When* the Person sends the ++failure++ to the chat from its row
*Then* the chat is sent "The Story UI did not open" with its context, to be fixed  
  *And* the row's status says sent to the chat, and its icon turns to the yellow ⋯ fixing icon  
  *But* the row no longer offers Send

#### Scenario Outline: Each failure's row shows the icon of how far its fix has come

*Given* the chat bar holds the ++failure++ "{failure}", and its ++fix stage++ is {fix stage}
*When* the Person opens the ++failure dashboard++ from its ++failure icon++
*Then* the failure's row shows the {colour} {icon} icon and the failure's full text "{failure}"

##### Examples

| example | failure | fix stage | colour | icon |
| --- | --- | --- | --- | --- |
| raised | The Story UI did not open | not sent to the chat | red | ▲ raised |

#### Scenario: A failure too long for one line shows its whole words in its row

*Given* the chat bar holds the ++failure++ "The Story UI did not open: its start script names port 5173, which the Board's server holds, so the Story UI stopped before it answered" with the context "Pressing the Story UI on the health panel"  
*When* the Person opens the ++failure dashboard++ from its ++failure icon++  
*Then* the failure's row shows the failure's whole words, "The Story UI did not open: its start script names port 5173, which the Board's server holds, so the Story UI stopped before it answered", carried on over as many lines as they need  
  *And* the context "Pressing the Story UI on the health panel" shows beneath them
