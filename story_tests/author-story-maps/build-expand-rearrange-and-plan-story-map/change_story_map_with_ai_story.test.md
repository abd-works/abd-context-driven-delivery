---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Build, Expand, Rearrange And Plan Story Map <!-- id:ep-i7k4s8 -->

The scenarios of the story map's Change Story Map With AI, written as the Story UI app's own four stories. Moved on 2026-11-24 from the sub-epic Author Story Changes With AI, which held that one story, into Build, Expand, Rearrange And Plan Story Map, whose outcome it serves.

### Domain terms

- ++AI chat panel++ — a chat beside the story map that takes requests for map changes.
- ++proposal++ — the map changes the AI suggests, shown before they apply.

> Evidence for this sub-epic: `C:\dev\story-ui\.context\story-map.md` (Intended stories of the Story UI app). The values below are examples, not observed data.

## Examples

### proposals

| proposal | change |
| --- | --- |
| ++split Move Ticket++ | Move Ticket becomes Move Ticket Forward and Move Ticket Back |

## Story: Open AI Chat Panel <!-- id:st-in87k0 -->

### Evidence

| Source | Note |
|--------|------|
| `C:\dev\story-ui\.context\story-map.md` | AI chat panel |

#### Scenario: The AI chat opens beside the story map <!-- id:sc-9428r0 -->

*Given* the checkout-flow story map is open <!-- id:st-r7wj9k -->  
*When* the Story Designer opens the AI chat <!-- id:st-ifex3d -->  
*Then* the AI chat panel opens beside the map <!-- id:st-5y1nxu -->

## Story: Request AI Story Change <!-- id:st-bvdebk -->

### Evidence

| Source | Note |
|--------|------|
| `C:\dev\story-ui\.context\story-map.md` | request an AI story change |

#### Scenario: A request becomes a proposal <!-- id:sc-8az9ni -->

*Given* the AI chat panel is open on the checkout-flow story map <!-- id:st-uplhfh -->  
*When* the Story Designer asks for Move Ticket to be split <!-- id:st-g8mizt -->  
*Then* the AI proposes ++split Move Ticket++ <!-- id:st-zttiwy -->

## Story: Review Proposed Map Changes <!-- id:st-e1knzt -->

### Evidence

| Source | Note |
|--------|------|
| `C:\dev\story-ui\.context\story-map.md` | review proposed changes |

#### Scenario: Each proposed change shows before it applies <!-- id:sc-fd5px1 -->

*Given* the AI has proposed ++split Move Ticket++ <!-- id:st-r1h4aq -->  
*When* the Story Designer opens the proposal <!-- id:st-z9jwuc -->  
*Then* Move Ticket shows as replaced by Move Ticket Forward and Move Ticket Back <!-- id:st-q5ehdp -->  
  *But* the story map is not changed yet <!-- id:st-blfhwf -->

## Story: Apply AI Change To Story Map <!-- id:st-2hjv9m -->

### Evidence

| Source | Note |
|--------|------|
| `C:\dev\story-ui\.context\story-map.md` | apply an AI change |

#### Scenario: Accepting the proposal writes it to the story map <!-- id:sc-n6ta1i -->

*Given* the Story Designer has reviewed ++split Move Ticket++ <!-- id:st-4mvfi9 -->  
*When* the Story Designer accepts it <!-- id:st-g6tsh6 -->  
*Then* Move Ticket Forward and Move Ticket Back replace Move Ticket on the story map <!-- id:st-yvw3sc -->

#### Scenario: Rejecting the proposal leaves the story map as it was <!-- id:sc-ugtqdx -->

*Given* the Story Designer has reviewed ++split Move Ticket++ <!-- id:st-d10svs -->  
*When* the Story Designer rejects it <!-- id:st-94bb06 -->  
*Then* Move Ticket stays on the story map <!-- id:st-5hfed4 -->
