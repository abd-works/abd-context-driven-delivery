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
- ++failure message++ — the failure shown whole above the bar: its words, its context, the stage of its fix and its root cause once found, Fix and ✕ (`harness/chat-ui/pane/hooks/error-display/failure-view.tsx` *FailureView*).
- ++fix stage++ — how far the chat has come fixing the failure: fixing, then fixed, reload or reinstall, each said in words (`failure-client.ts` `FIX_STAGES_SAID`).

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md`, Open Failure From Its Icon | Requested 2026-12-08, "clicking shows the message": the whole message above the bar, with its context, the stage of its fix and its root cause, Fix and ✕; pressing it again closes it |
| `harness/chat-ui/pane/hooks/error-display/failure-icon.test.tsx` | Observed (`claude plugin test`): Open the failure's message from its icon; Close the failure's message from its icon; A newer failure shows closed, as its icon alone, after an older one was opened; Open a new failure's message from its icon while it pulses |
| `harness/chat-ui/pane/hooks/error-display/failure-client.ts` `toggleFailure`, `openedFailure` | the opened failure is kept by its words, so a newer failure shows closed |

#### Scenario: Open the failure's message from its icon

*Given* the chat bar holds the ++failure++ "The Story UI did not open" with the context "Pressing the Story UI on the health panel"  
  *But* nobody has sent it to the chat to be fixed  
*When* the Person opens the failure from its ++failure icon++  
*Then* the ++failure message++ shows above the bar, saying "The Story UI did not open" in red  
  *And* the context "Pressing the Story UI on the health panel" shows beneath it  
  *And* Fix and ✕ are offered

#### Scenario: Open the message of a failure the chat is fixing

*Given* the chat bar holds the ++failure++ "The Story UI did not open"  
  *And* the chat reports the ++fix stage++ fixing, with the root cause "the Story UI's start script names a port another app holds"  
*When* the Person opens the failure from its ++failure icon++  
*Then* the ++failure message++ says "The Story UI did not open" in yellow  
  *And* it says The chat is fixing this.  
  *And* it says Root cause: the Story UI's start script names a port another app holds  
  *But* Fix is not offered again

#### Scenario: Close the failure's message from its icon

*Given* the ++failure message++ of "The Story UI did not open" is open above the bar  
*When* the Person presses the ++failure icon++ again  
*Then* the failure message no longer shows  
  *And* the failure icon still shows in red

#### Scenario: A newer failure shows closed after an older one was opened

*Given* the Person opened the ++failure message++ of "The Story UI did not open"  
*When* the Person reads the board and it fails with the failure "The board did not load", with the context "Reading the board"  
*Then* no failure message shows above the bar  
  *And* the ++failure icon++ shows "The board did not load" in red

#### Scenario: Open a new failure's message while its icon pulses

*Given* the Person pressed Fix on "The Story UI did not open" and the chat did not take the prompt  
  *And* the ++failure icon++ pulses with the new failure "The fix did not reach the chat"  
*When* the Person opens the failure from its failure icon  
*Then* the ++failure message++ shows "The fix did not reach the chat" above the bar
