---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Save And Share Changes <!-- id:ep-q3vya8 -->

### Domain terms

- ++save event++ — one record of a save of the story map, listed in its save history.
- ++view state++ — what is open, collapsed and selected in the editor.
- ++real-time session++ — two or more Story Designers on the same map at once.

> Evidence for this sub-epic: `C:\dev\story-ui\.context\story-map.md` (Intended stories of the Story UI app). The values below are examples, not observed data.

## Examples

### saves of the checkout-flow story map

| save | at | change |
| --- | --- | --- |
| ++first save++ | 6 Nov 21:00 | added Maintain Tickets |
| ++second save++ | 6 Nov 22:10 | renamed Ticket Archive |
| ++third save++ | 6 Nov 23:30 | split Move Ticket |

## Story: Test Story UI Editor On Session Story Map <!-- id:st-ujcr6i -->

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md` | Requested 2026-11-06: each app tested on a real session before the board or chat bar invokes it |

#### Scenario: Each gap a spec finds becomes an Intended story <!-- id:sc-9p8mo5 -->

*Given* checkout-flow's session has a story map <!-- id:st-c4suzf -->  
*When* the Agent runs the editor's specs on checkout-flow's story map <!-- id:st-42yo36 -->  
*Then* every spec that fails names its gap <!-- id:st-j6rjz9 -->  
  *And* each gap is added to the Story UI app's story map as an Intended story <!-- id:st-csjmwh -->

## Story: Record One Save Event Per Save <!-- id:st-k586qz -->

### Evidence

| Source | Note |
|--------|------|
| `C:\dev\story-ui\.context\story-map.md` | one save event per save |

#### Scenario: A save records exactly one save event <!-- id:sc-5hsuy2 -->

*Given* the checkout-flow story map has unsaved changes to three stories <!-- id:st-nnxlyb -->  
*When* the Story Designer saves <!-- id:st-mpyrct -->  
*Then* one save event is recorded for the three changes <!-- id:st-id1u02 -->

## Story: Browse Save History <!-- id:st-ujgb0f -->

### Evidence

| Source | Note |
|--------|------|
| `C:\dev\story-ui\.context\story-map.md` | save history |

#### Scenario: The save history lists every save, newest first <!-- id:sc-ootgas -->

*Given* the checkout-flow story map has the ++first save++, ++second save++ and ++third save++ <!-- id:st-f5itwb -->  
*When* the Story Designer opens the save history <!-- id:st-sykthh -->  
*Then* the three saves are listed, the ++third save++ first, each with its time and change <!-- id:st-va2br1 -->

## Story: Recover Workspace View State <!-- id:st-ercvjb -->

### Evidence

| Source | Note |
|--------|------|
| `C:\dev\story-ui\.context\story-map.md` | recover view state |

#### Scenario: Reopening the workspace restores the view <!-- id:sc-a8xxnm -->

*Given* the Story Designer closed the workspace with Maintain Tickets open and Activate Ticket selected <!-- id:st-jumolu -->  
*When* the Story Designer reopens the workspace <!-- id:st-xvn84j -->  
*Then* Maintain Tickets is open again <!-- id:st-qzjdh9 -->  
  *And* Activate Ticket is selected <!-- id:st-uwqmy2 -->

## Story: Join Real-Time Story Map Session <!-- id:st-qbwvkp -->

### Evidence

| Source | Note |
|--------|------|
| `C:\dev\story-ui\.context\story-map.md` | real-time story map session |

#### Scenario: Two designers see each other's changes as they happen <!-- id:sc-xi0tu7 -->

*Given* a second Story Designer has the checkout-flow story map open <!-- id:st-p8oiov -->  
*When* the Story Designer opens the same story map <!-- id:st-vwzx86 -->  
*Then* each sees the other's changes as they happen <!-- id:st-ysj2x8 -->

## Story: Reconcile Concurrent View State Changes <!-- id:st-trt1ni -->

### Evidence

| Source | Note |
|--------|------|
| `C:\dev\story-ui\.context\story-map.md` | reconcile concurrent view state |

#### Scenario: Both designers' view changes are kept <!-- id:sc-ebvgbr -->

*Given* two Story Designers are in a real-time session on the checkout-flow story map <!-- id:st-auh547 -->  
*When* one opens Maintain Tickets while the other collapses Steer Ticket Sessions <!-- id:st-0odzke -->  
*Then* both changes are kept for both designers <!-- id:st-9fz615 -->
