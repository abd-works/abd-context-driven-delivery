---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Review Graph Violations In Files App <!-- id:ep-yworcu -->

### Domain terms

- ++live graph++ — the session's knowledge graph as it stands now, read again for a file when that file changes (`SessionGraph.alone`), holding every violation found in the files read.
- ++violation++ — a rule a node breaks, with its practice, file and the lines it covers.
- ++graph view++ — the Files app's file bar showing the practice trees of the session's graph for the files it lists.
- ++fix++ — the action the chat runs for a violation, a rule, or every violation shown, with the node, file and lines, rule, excerpt and message.
- ++fidelity dot++ — a coloured square on the chat bar for a fidelity of the stages shown; a red number on it is its violation count.

> In steps: ++example++ names a row of a table below; ${field} is a column of the scenario's Examples.

> Evidence: every scenario here is Intended. The Files app on release-2 marks the open file's broken rules with the Rules toggle on (Built 2026-11-15), and the Graph app does the rest in its own page (Observed, `.context/story-map.md` Review Violations In Graph App); the board and the chat bar count violations from the last validation report today.

## Examples

### checkout-flow violations

| violation | practice | rule | file | lines |
| --- | --- | --- | --- | --- |
| ++Process Ticket Archive name++ | Stories | story-name-captures-system-mechanic | .context/story-map.md | 311 to 313 |
| ++Handle Ticket Deletion name++ | Stories | story-name-captures-system-mechanic | .context/story-map.md | 315 to 317 |
| ++Activate Ticket name++ | Clean Engineering | use-intention-revealing-names | space/kanban/ticket.py | 460 to 460 |

*Move Ticket size*, a right-size-story-nodes example, and *Ticket details budget*, a screen-story-budget example drawn in the information architecture's diagram, whose reader records no stories per screen, left the examples on 2026-11-17 (decided by the person): the switch is shown with the three above. *Handle Ticket Deletion name* and *Process Ticket Archive name* are the verb-noun-format examples since 2026-11-16 (decided by the person): the real check passes *Delete Ticket*, a verb and a noun, and also an opening word it does not list, such as *Ticket*, so the examples open with a generic verb (handle, process), which the graph lists for the judgment. Since 2026-11-22 verb-noun-format passes a generic verb and the judged rule story-name-captures-system-mechanic lists the story as a candidate, so these two are its examples: the graph view shows each as a candidate, not as an error.

### checkout-flow violation counts

| fidelity | count |
| --- | --- |
| Stories story map | 2 |
| Clean Engineering code | 1 |

## Story: Show Only Violating Nodes In Files App <!-- id:st-34pt6z -->

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-15 | "we basically ingest all of the stories and functionality that the Graph application can do" |
| Graph app, Show Only Violations, Filter Violations By Rule (Observed) | `FilterView.tsx`, `Filter._fails_selected_rule` |
| person's decision, 2026-11-16 | Violations is a node filter: it applies together with the file list, narrowing the nodes of the files listed, never replacing the list. |

#### Scenario: The Violations switch keeps only nodes that break a rule <!-- id:sc-8maqav -->

*Given* the Files app shows checkout-flow's graph with Stories and Clean Engineering on <!-- id:st-rlyz9g -->  
*When* the Person turns on Violations <!-- id:st-c5h32a -->  
*Then* the graph view holds only the nodes of Process Ticket Archive name, Handle Ticket Deletion name and Activate Ticket name <!-- id:st-k76tiu -->  
  *And* each of them lists only the rules it breaks or is a candidate for <!-- id:st-embozy -->

#### Scenario: Choosing a rule keeps only the nodes that break it <!-- id:sc-6lcrpx -->

*Given* the Files app shows checkout-flow's violating nodes <!-- id:st-a7a5v6 -->  
*When* the Person chooses the rule story-name-captures-system-mechanic <!-- id:st-x6dqin -->  
*Then* the graph view holds only Process Ticket Archive name and Handle Ticket Deletion name <!-- id:st-fdho1j -->

## Story: See Rules Under Node In Files App <!-- id:st-jb8cfv -->

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-15 | "we basically ingest all of the stories and functionality that the Graph application can do" |
| Graph app, See Rules Under Node, Hover Violating Rule For Message (Observed) | `Node.rule_category`, `GraphView.tsx` `violationHint` |

#### Scenario: A node lists its passing, broken and prompt rules <!-- id:sc-xyoqgs -->

*Given* the Files app shows checkout-flow's graph <!-- id:st-yeqmmw -->  
*When* the Person opens the rules of the Handle Ticket Deletion story <!-- id:st-ksv4jq -->  
*Then* story-name-captures-system-mechanic shows a candidate <!-- id:st-xaxjhe -->  
  *And* its other rules show passing, or as prompts where they have no check <!-- id:st-72uq8g -->  
  *And* Handle Ticket Deletion is marked in the tree as breaking a rule <!-- id:st-oy4cnu -->

#### Scenario: Hovering a broken rule shows its message <!-- id:sc-0afo5s -->

*Given* the rules of the Handle Ticket Deletion story are open <!-- id:st-7fjjns -->  
*When* the Person hovers over story-name-captures-system-mechanic <!-- id:st-3a74h8 -->  
*Then* the graph view shows Handle Ticket Deletion name's message <!-- id:st-jy30i7 -->

## Story: Open Violation In Files App Source <!-- id:st-dud5w5 -->

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-15 | "we basically ingest all of the stories and functionality that the Graph application can do" |
| Graph app, Open Violation In Source (Observed); Files app, Mark Lines A Broken Rule Names (Built) | `SourceView.tsx`, `session.file` violations |

#### Scenario: Selecting a broken rule opens its lines unfolded <!-- id:sc-5z8zue -->

*Given* the rules of the Activate Ticket node are open <!-- id:st-cb1906 -->  
*When* the Person selects use-intention-revealing-names <!-- id:st-bkbkag -->  
*Then* ticket.py opens at line 460, unfolded <!-- id:st-8n7wc2 -->  
  *And* the rule and Activate Ticket name's message show above the line <!-- id:st-0okwdy -->

## Story: Fix Graph Violations From Files App <!-- id:st-oa4l20 -->

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-06 | "board and chat ... fix"; "/fix is a first class action; fix rule; file; default across all rules / files" |
| artifact comment, 2026-11-06 | "fix button belongs on rule not top" |
| Graph app, Copy Correct Prompt (Observed) | `source/violation-prompt.ts` |

#### Scenario: Fixing one violation sends it alone to the chat <!-- id:sc-wiintj -->

*Given* the Files app shows checkout-flow's violating nodes, opened from the chat <!-- id:st-fhwnl1 -->  
*When* the Person fixes Process Ticket Archive name <!-- id:st-te0vsc -->  
*Then* the chat that opened the page receives the fix for Process Ticket Archive name, with its node, file, lines, rule, excerpt and message <!-- id:st-l0gjvt -->  
  *And* Handle Ticket Deletion name stays unfixed <!-- id:st-zmran6 -->

#### Scenario: Fixing a rule sends every violation of it <!-- id:sc-ppyths -->

*Given* story-name-captures-system-mechanic holds Process Ticket Archive name and Handle Ticket Deletion name <!-- id:st-5dr6yx -->  
*When* the Person fixes the rule story-name-captures-system-mechanic <!-- id:st-4i8dct -->  
*Then* the chat receives one fix for both story-name-captures-system-mechanic candidates <!-- id:st-6lni1q -->

#### Scenario: Fixing all sends every violation the graph view shows <!-- id:sc-s0gfcm -->

*Given* the graph view shows only the Stories practice's 2 violations <!-- id:st-y8iczg -->  
*When* the Person fixes all <!-- id:st-v6pu92 -->  
*Then* the chat receives one fix for Process Ticket Archive name and Handle Ticket Deletion name <!-- id:st-qcsr44 -->  
  *But* not for the Clean Engineering violation, which the graph view does not show <!-- id:st-uekow9 -->

#### Scenario: Fixing a rule in the file view comments on each place it breaks <!-- id:sc-62ijqe -->

*Given* the Files app shows checkout-flow's story map with its rules, opened from checkout-chat, which has checked in <!-- id:st-f5cuq0 -->  
*When* the Person fixes the rule story-name-captures-system-mechanic in the file view <!-- id:st-isjok0 -->  
*Then* the checkout-chat queue holds one fill with a fix comment on Process Ticket Archive's line and one on Handle Ticket Deletion's line <!-- id:st-z3vyed -->  
  *And* both comments show on the story map as sent <!-- id:st-5m8ccm -->

#### Scenario: Fixing one place in the file view sends it alone <!-- id:sc-4sflai -->

*Given* the Files app shows checkout-flow's story map with its rules, opened from checkout-chat, which has checked in <!-- id:st-s1kjtf -->  
*When* the Person fixes story-name-captures-system-mechanic on Handle Ticket Deletion's line in the file view <!-- id:st-7tswt3 -->  
*Then* the checkout-chat queue holds one fill with the fix comment on Handle Ticket Deletion's line alone <!-- id:st-vsapet -->

#### Scenario: Fixing all in the file view sends every broken place <!-- id:sc-6f0far -->

*Given* the Files app shows checkout-flow's story map with its rules, opened from checkout-chat, which has checked in <!-- id:st-vwm02g -->  
*When* the Person fixes all in the file view <!-- id:st-0tk41q -->  
*Then* the checkout-chat queue holds one fill with a fix comment on every place a rule breaks the story map <!-- id:st-mmia03 -->

#### Scenario: A fixed violation leaves the graph view once its file is read again <!-- id:sc-0dsg0t -->

*Given* the chat has worked on the fix for Process Ticket Archive name <!-- id:st-5qr1bc -->  
*When* the Files app reads story-map.md again <!-- id:st-6fq49h -->  
*Then* Process Ticket Archive name leaves the graph view <!-- id:st-vsx10t -->  
  *And* Handle Ticket Deletion name stays <!-- id:st-k94fox -->

## Story: Fix Graph Violations From Chat Bar <!-- id:st-1uq958 -->

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-06 | "board and chat ... fix" |

#### Scenario: Fix in the action picker fixes the selected fidelities' violations <!-- id:sc-hc3xci -->

*Given* checkout-flow's live graph holds 3 violations <!-- id:st-az69ax -->  
  *And* only the Stories story map dot is selected on the chat bar <!-- id:st-ncd8yn -->  
*When* the Person runs Fix from the action picker <!-- id:st-banmhl -->  
*Then* the chat receives the fix for Process Ticket Archive name and Handle Ticket Deletion name <!-- id:st-m3jvum -->

## Story: Count Session Violations From Live Graph <!-- id:st-5v0tnu -->

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-06 | "default is to have a graph and just read the violations"; "board and chat generate" |

#### Scenario: Each fidelity dot counts its violations from the live graph <!-- id:sc-fd5b8t -->

*Given* checkout-flow's live graph holds 3 violations <!-- id:st-hwap1k -->  
*When* the chat bar reads checkout-flow's session <!-- id:st-bge61b -->  
*Then* the Stories story map dot shows 2 and the Clean Engineering code dot 1 <!-- id:st-6lzqje -->

#### Scenario: A file read again updates the dots without a validate <!-- id:sc-5j01jf -->

*Given* the Stories story map dot shows 2 <!-- id:st-cg7x3y -->  
  *But* no validate has run since <!-- id:st-guzz00 -->  
*When* the Files app reads story-map.md again, after Process Ticket Archive name was fixed <!-- id:st-1cd0lk -->  
*Then* the Stories story map dot shows 1 <!-- id:st-1vrrq1 -->

#### Scenario: A session not generated yet shows no counts <!-- id:sc-wel9w3 -->

*Given* billing-report is the active ticket <!-- id:st-a4obgj -->  
  *But* no change has been generated for billing-report <!-- id:st-m5j3s3 -->  
*When* the chat bar reads billing-report's session <!-- id:st-9pe0uu -->  
*Then* billing-report's dots show no counts <!-- id:st-3wux45 -->

## Story: Count Fidelity Violations From Live Graph <!-- id:st-m4i78v -->

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-06 | "default is to have a graph and just read the violations"; "board and chat generate" |
| backlog, `.sessions/_backlog/fully-integrated-app-flow.md` | "better graph integration - load up front on session open, show all violations as a result of graph, no need for explicit run" |

#### Scenario Outline: Each tile counts its fidelity's violations from the live graph <!-- id:sc-zf169n -->

*Given* checkout-flow's live graph holds 3 violations <!-- id:st-2bjo4u -->  
*When* the board shows checkout-flow's ${fidelity} tile <!-- id:st-bajllw -->  
*Then* the tile shows ${count} violations <!-- id:st-yz8x93 -->

##### Examples

| fidelity | count |
| --- | --- |
| Stories story map | 2 |
| Clean Engineering code | 1 |
