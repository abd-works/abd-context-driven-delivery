---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: View Story Map <!-- id:ep-pnfbcs -->

### Domain terms

- ++story map++ — epics, sub-epics and stories, drawn in lanes by the Story UI editor.
- ++node++ — an epic, sub-epic, story or scenario on the map.

> Evidence for this sub-epic: `C:\dev\story-ui\.context\story-map.md` (Intended stories of the Story UI app). The values below are examples, not observed data.

## Examples

### story maps in the workspace

| story map | file |
| --- | --- |
| ++checkout-flow story map++ | .sessions/checkout-flow/story-map.md |
| ++billing-report story map++ | .sessions/billing-report/story-map.md |

## Story: Pick Story Map From Dashboard <!-- id:st-fp2yvq -->

### Evidence

| Source | Note |
|--------|------|
| `C:\dev\story-ui\.context\story-map.md` | Story Map Dashboard for choosing which map to open |

#### Scenario: The dashboard lists every story map to pick from <!-- id:sc-09y2bw -->

*Given* the workspace holds the ++checkout-flow story map++ and the ++billing-report story map++ <!-- id:st-99f37y -->  
*When* the Story Designer opens the dashboard <!-- id:st-wb500t -->  
*Then* both story maps are listed <!-- id:st-10iqll -->

#### Scenario: Picking a story map opens it <!-- id:sc-dypf3b -->

*Given* the dashboard lists both story maps <!-- id:st-drqbqa -->  
*When* the Story Designer picks the ++billing-report story map++ <!-- id:st-bs9c7u -->  
*Then* the editor opens the ++billing-report story map++ <!-- id:st-4d21v6 -->

## Story: Browse Nested SubEpic Lanes <!-- id:st-q8h523 -->

### Evidence

| Source | Note |
|--------|------|
| `C:\dev\story-ui\.context\story-map.md` | nested sub-epic lanes |

#### Scenario: A nested sub-epic shows its lanes under it <!-- id:sc-7d77fi -->

*Given* the epic Connect Sessions Across Channels And Apps holds the sub-epic Check Work In Generate <!-- id:st-r6nic7 -->  
*When* the Story Designer opens Check Work In Generate <!-- id:st-df59aj -->  
*Then* its stories show in a lane under it <!-- id:st-maabbb -->

## Story: Inspect Selected Node Fields <!-- id:st-5mzaaf -->

### Evidence

| Source | Note |
|--------|------|
| `C:\dev\story-ui\.context\story-map.md` | node inspector |

#### Scenario: Selecting a story shows its fields <!-- id:sc-71j1rq -->

*Given* the ++checkout-flow story map++ is open <!-- id:st-ir696a -->  
*When* the Story Designer selects the story Activate Ticket <!-- id:st-fjmtgw -->  
*Then* the inspector panel shows its name, actor and evidence <!-- id:st-irhum2 -->

## Story: Show And Hide Scenarios And Examples <!-- id:st-r11kgf -->

### Evidence

| Source | Note |
|--------|------|
| `C:\dev\story-ui\.context\story-map.md` | show and hide scenarios |

#### Scenario: Hiding scenarios leaves only the stories <!-- id:sc-v3qqog -->

*Given* the story Activate Ticket shows its scenarios and examples <!-- id:st-rp79zz -->  
*When* the Story Designer hides scenarios <!-- id:st-esku63 -->  
*Then* the scenarios and examples are hidden <!-- id:st-w77j1e -->  
  *And* the story card stays <!-- id:st-nmlvgq -->
