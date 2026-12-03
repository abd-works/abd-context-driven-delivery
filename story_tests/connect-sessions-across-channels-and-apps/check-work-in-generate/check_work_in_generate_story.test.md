---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Check Work In Generate <!-- id:ep-2ngwvg -->

### Domain terms

- ++generate++ — the action that writes a fidelity's files for the picked practices, then reloads the graph and judges the rules.
- ++latest graph++ — the knowledge graph generate reloads from the session's files, holding every violation.
- ++violation++ — a rule a node breaks, with its practice, file and the lines it covers.
- ++fix++ — the action that sends `/actions-fix` for a violation, a rule, a file or every violation.

> In steps: ++example++ names a row of a table below; ${field} is a column of the scenario's Examples.

## Examples

### checkout-flow violations

| violation | practice | rule | file | lines |
| --- | --- | --- | --- | --- |
| ++Ticket Archive name++ | Stories | verb-noun-format | .context/story-map.md | 86 to 88 |
| ++Delete Ticket name++ | Stories | verb-noun-format | .context/story-map.md | 90 to 92 |
| ++Ticket details budget++ | UX | screen-story-budget | harness/.context/information-architecture.drawio | 8 to 10 |
| ++Activate Ticket name++ | Clean Engineering | use-intention-revealing-names | space/kanban/ticket.py | 212 to 213 |

## Story: Refresh Graph After Generate <!-- id:st-1z0o4q -->

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-06 | "generate → load refreshed graph based on changes immediately" |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario: Generate reloads the graph from the changed files <!-- id:sc-c12rx8 -->

*Given* checkout-flow is the active ticket, with Stories, UX and Clean Engineering enabled <!-- id:st-ibr33w -->  
  *But* no change has been generated yet <!-- id:st-1avqaz -->  
*When* the Person generates checkout-flow's files <!-- id:st-hx9eg6 -->  
*Then* the graph reloads from the changed files <!-- id:st-sijlfm -->  
  *And* the band says the latest graph holds 4 violations <!-- id:st-yvtp0k -->

#### Scenario: Generate with no practice picked is refused <!-- id:sc-gzcq93 -->

*Given* checkout-flow is the active ticket <!-- id:st-g02lh3 -->  
  *But* no practice is picked on the band <!-- id:st-d9113o -->  
*When* the Person generates checkout-flow's files <!-- id:st-ztfh6o -->  
*Then* nothing is generated and the graph is not reloaded <!-- id:st-39qwa6 -->  
  *And* the band says to pick at least one practice <!-- id:st-j0k91l -->

## Story: Attach Violations To Latest Graph <!-- id:st-b1inxf -->

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-06 | "violations now attached to latest graph automatically" |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario Outline: The latest graph's violations show on every view <!-- id:sc-z8ek1z -->

*Given* checkout-flow is the active ticket <!-- id:st-sv9r6f -->  
*When* generate reloads the graph <!-- id:st-t5d7qo -->  
*Then* the ++${violation}++ violation shows on the band's ${practice} square <!-- id:st-n1hiwp -->  
  *And* it shows on checkout-flow's tile, the story map's cards and the Inspector <!-- id:st-pjrbxy -->

##### Examples

| violation | practice |
| --- | --- |
| Ticket Archive name | Stories |
| Ticket details budget | UX |
| Activate Ticket name | Clean Engineering |

#### Scenario: A fixed violation leaves every view <!-- id:sc-mwss4k -->

*Given* the latest graph holds the ++Ticket Archive name++ violation <!-- id:st-dxycri -->  
*When* the Person fixes the ++Ticket Archive name++ violation <!-- id:st-1vgqit -->  
*Then* the graph reloads <!-- id:st-7yb298 -->  
  *And* the violation leaves the band, the tile, the story map and the Inspector <!-- id:st-hvhuw4 -->

## Story: Judge Rules During Generate <!-- id:st-lysef9 -->

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-06 | "judge validation must be part of generate, eg merge the two actions" |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario: Generate judges the rules and groups the violations by rule <!-- id:sc-5uutd7 -->

*Given* checkout-flow is the active ticket <!-- id:st-5kk5kd -->  
  *But* no change has been generated yet <!-- id:st-x8yuul -->  
*When* generate writes checkout-flow's files <!-- id:st-rowbjp -->  
*Then* each violation card in the Inspector names the rule it broke <!-- id:st-ix6v0n -->  
  *And* the cards are grouped by rule, with verb-noun-format holding 2 <!-- id:st-4vudhu -->  
  *And* no separate validate run is needed <!-- id:st-845ulm -->

## Story: Fix Graph Violations <!-- id:st-avso6b -->

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-06 | "fix is a first class action; fix rule; file; default across all rules / files" |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario: Fix with nothing picked fixes every violation <!-- id:sc-cjjlww -->

*Given* checkout-flow's latest graph holds the 4 ++checkout-flow violations++ <!-- id:st-zovkkn -->  
  *And* fix is the band's action <!-- id:st-w9sgu5 -->  
*When* the Person runs fix <!-- id:st-j6g6a9 -->  
*Then* `/actions-fix` runs on every violation <!-- id:st-3rjirt -->  
  *And* the graph reloads with none left <!-- id:st-ze1wtr -->

#### Scenario Outline: Fix runs on the scope the Person picks <!-- id:sc-uax93q -->

*Given* checkout-flow's latest graph holds the 4 ++checkout-flow violations++ <!-- id:st-d5srpl -->  
*When* the Person fixes ${scope} <!-- id:st-8wv8uu -->  
*Then* `/actions-fix` runs on ${fixed} <!-- id:st-uz9sxs -->  
  *And* ${left} violations stay on the latest graph <!-- id:st-0d46tf -->

##### Examples

| scope | fixed | left |
| --- | --- | --- |
| the rule verb-noun-format | Ticket Archive name and Delete Ticket name | 2 |
| the file space/kanban/ticket.py | Activate Ticket name | 3 |

#### Scenario: Fix with no violations does nothing <!-- id:sc-kp8fxt -->

*Given* checkout-flow's latest graph holds no violations <!-- id:st-wzvl9x -->  
*When* the Person runs fix <!-- id:st-9ey8mh -->  
*Then* no fix is sent <!-- id:st-6awouh -->  
  *And* the band says the latest graph holds no violations here <!-- id:st-ozepn7 -->

## Story: Validate Fidelity On Demand <!-- id:st-n6t2yl -->

### Evidence

| Source | Note |
|--------|------|
| artifact comment, 2026-11-06 | "validate is a slash command story only now" |

#### Scenario: Validate runs only as the slash command <!-- id:sc-dtg11t -->

*Given* checkout-flow's story map has been written <!-- id:st-1b7vpc -->  
*When* the Agent runs `/actions-validate` on .context/story-map.md <!-- id:st-6fhjmv -->  
*Then* a validation report is written for story-map.md <!-- id:st-e3xc86 -->  
  *And* the board and the chat bar offer no Validate of their own <!-- id:st-tv4x7r -->

## Story: Check Graph Rules When An Artifact Changes <!-- id:st-9hvnfh -->

### Evidence

| Source | Note |
|--------|------|
| `.sessions/_backlog/fully-integrated-app-flow.md` "Validate on save" | when an artifact in a session changes, the graph rules run on it and the band's violation count updates, with no explicit validate |
| `story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_graph_rules_when_an_artifact_changes_story.test.py` | each scenario below, run on the session's real graph through the cdd server's tools |
| `harness/chat-ui/pane/hooks/chat-bar/changed-artifact.test.ts` | the chat bar calls session.check_changed_artifact after an edit that went through, and reads the board again |

### Examples

| story map | file | holds |
| --- | --- | --- |
| ++one sub-epic map++ | .context/story-map.md | the epic Manage Customer Orders holding the one sub-epic Place New Order, which breaks child-count-fits-layer |
| ++place order map++ | .context/story-map.md | the epic Place New Order holding its four stories, which breaks no graph rule |

#### Scenario: An edited story map's broken rule is counted on the chat bar <!-- id:sc-d7a8m9 -->

*Given* checkout-flow works on Stories, its story map generated <!-- id:st-l9gcmc -->  
  *But* no validate has run on it <!-- id:st-9sol95 -->  
*When* the Agent edits .context/story-map.md into the ++one sub-epic map++ <!-- id:st-qy6mdj -->  
*Then* the graph rules run on .context/story-map.md for stories-story-map, with no explicit validate <!-- id:st-r62zhc -->  
  *And* the chat bar counts 1 violation on stories-story-map <!-- id:st-uggm65 -->

#### Scenario: A fixed story map leaves the chat bar's count <!-- id:sc-eyxgu2 -->

*Given* checkout-flow's story map is the ++one sub-epic map++, its 1 violation counted on the chat bar <!-- id:st-azvblu -->  
*When* the Agent edits .context/story-map.md into the ++place order map++ <!-- id:st-760n5x -->  
*Then* the graph rules run on .context/story-map.md again <!-- id:st-j2gt1m -->  
  *And* the chat bar counts no violation on stories-story-map <!-- id:st-brxxt0 -->

#### Scenario: A file no fidelity the chat bar shows declares is not checked <!-- id:sc-l1qls3 -->

*Given* checkout-flow works on Stories <!-- id:st-y090r2 -->  
*When* the Agent edits README.md <!-- id:st-s50k5m -->  
*Then* no graph rule runs on README.md <!-- id:st-svcklj -->  
  *And* no validation report is written <!-- id:st-fx2p8s -->

#### Scenario: An edit that failed is not checked <!-- id:sc-1jqlth -->

*Given* checkout-flow's story map is the ++one sub-epic map++ <!-- id:st-r8tyip -->  
*When* the Agent's edit of .context/story-map.md fails <!-- id:st-vhtdpv -->  
*Then* the chat bar asks for no check of .context/story-map.md <!-- id:st-n7dsy3 -->
