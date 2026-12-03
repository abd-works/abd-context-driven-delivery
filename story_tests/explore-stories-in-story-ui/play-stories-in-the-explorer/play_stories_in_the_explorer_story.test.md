---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Play Stories In The Explorer <!-- id:ep-xwj8z2 -->

### Domain terms

- ++story explorer++ — the view that plays a story's steps on its design canvas screen.
- ++step++ — one Given, When or Then of a scenario; the explorer moves through them in order.

> In steps: ${field} is a column of the scenario's Examples.

## Examples

### Activate Ticket's steps and what the design canvas frame shows

| step | text | frame shows |
| --- | --- | --- |
| 1 | Given checkout-flow is the active ticket, on its own branch pushed to origin | Checkout flow outlined |
| 4 | Then a dialog offers commit and push, chosen, and merge, not chosen | the switch dialog |
| 6 | Then billing-report is the active ticket with a thick orange outline | Billing report outlined |

## Story: Play The Next Story <!-- id:st-makgct -->

### Evidence

| Source | Note |
|--------|------|
| `harness/design_canvas/.context/story-map.md` | the explorer's Play next button (`explorer.dc.html`) |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario Outline: Playing on moves to the next step and its design canvas frame <!-- id:sc-twdpq3 -->

*Given* the story explorer shows Activate Ticket at step ${from} <!-- id:st-rpp7jn -->  
*When* the Person plays the next step <!-- id:st-kfrq12 -->  
*Then* step ${step} is selected <!-- id:st-wnqglz -->  
  *And* the design canvas frame shows ${frame shows} <!-- id:st-wnv486 -->

##### Examples

| from | step | frame shows |
| --- | --- | --- |
| 3 | 4 | the switch dialog |
| 5 | 6 | Billing report outlined |

#### Scenario: Playing past the last step moves to the next story <!-- id:sc-pdrd6w -->

*Given* the story explorer shows Activate Ticket at its last step <!-- id:st-1ikahs -->  
*When* the Person plays the next step <!-- id:st-imlywc -->  
*Then* the explorer moves to the next story's first step <!-- id:st-tiac6d -->

## Story: Hide And Show The Story Panel <!-- id:st-f8bk2c -->

### Evidence

| Source | Note |
|--------|------|
| `harness/design_canvas/.context/story-map.md` | the » and « buttons (`explorer.dc.html`) |

#### Scenario: Hiding the story panel gives the frame the whole explorer <!-- id:sc-egaaxt -->

*Given* the story explorer shows its story panel <!-- id:st-2082zx -->  
*When* the Person hides the story panel <!-- id:st-7cpt3f -->  
*Then* the design canvas screen fills the explorer <!-- id:st-ex4oqv -->

#### Scenario: Showing the panel again keeps the selected step <!-- id:sc-q8o240 -->

*Given* the story panel is hidden at Activate Ticket's step 4 <!-- id:st-vxy6gg -->  
*When* the Person shows the story panel <!-- id:st-1fnt5l -->  
*Then* the panel shows Activate Ticket's step 4 selected <!-- id:st-ddfyw7 -->

## Story: Return To Story UI Map <!-- id:st-i6rk31 -->

### Evidence

| Source | Note |
|--------|------|
| artifact comment, 2026-11-06 | the story explorer is its own view; closing it leaves the story map |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario: Closing the explorer leaves the story map where it was <!-- id:sc-o9qsc5 -->

*Given* the story explorer is open below checkout-flow's story map <!-- id:st-doy5sj -->  
*When* the Person closes the story explorer <!-- id:st-32uizd -->  
*Then* the explorer closes <!-- id:st-mx0aza -->  
  *And* the story map stays where it was, with Screen frames still on <!-- id:st-3v01hx -->

## Story: Test Story Explorer On Session Story Map <!-- id:st-bs27xu -->

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md` | Requested 2026-11-06: each app tested on a real session before the board or chat bar invokes it |

#### Scenario: Each gap a spec finds becomes an Intended story <!-- id:sc-zbumwr -->

*Given* checkout-flow's session has a story map with scenarios <!-- id:st-4rc0bu -->  
*When* the Agent runs the explorer's specs on checkout-flow's story map <!-- id:st-gy1l9r -->  
*Then* every spec that fails names its gap <!-- id:st-dvsfmi -->  
  *And* each gap is added to the Story UI app's story map as an Intended story <!-- id:st-y5dn68 -->
