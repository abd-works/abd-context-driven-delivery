---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Navigate The Story Tree <!-- id:ep-2xaxty -->

### Domain terms

- ++story tree++ — the story explorer's panel: epic, sub-epic, story, scenario and step, each collapsible.
- ++open request++ — text naming a story's or scenario's `path:line`, which an agent uses to open it in the file viewer.

> In steps: ++example++ names a row of a table below; ${field} is a column of the scenario's Examples.

## Examples

### explorer links

| link | story | scenario | step |
| --- | --- | --- | --- |
| ++Activate Ticket's first step++ | Activate Ticket | Activate a ticket with no branch | 1 |
| ++Open Ticket Session's first step++ | Open Ticket Session | Open the ticket's session | 1 |

## Story: Open The Explorer At A Story, Scenario And Step <!-- id:st-15gcjm -->

### Evidence

| Source | Note |
|--------|------|
| `harness/design_canvas/.context/story-map.md` | Open The Explorer At A Story, Scenario And Step (`explorer.dc.html`) |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario Outline: The explorer opens at the story, scenario and step it was sent to <!-- id:sc-9kan80 -->

*Given* checkout-flow's stories have design canvas screens <!-- id:st-bq7yp2 -->  
*When* the Person opens the explorer at ${story}, scenario "${scenario}", step ${step} <!-- id:st-vkwdd4 -->  
*Then* the story tree selects ${story} › ${scenario} › step ${step} <!-- id:st-whekpp -->  
  *And* the frame shows that step's design canvas screen <!-- id:st-acvmkc -->

##### Examples

| story | scenario | step |
| --- | --- | --- |
| Activate Ticket | Activate a ticket with no branch | 1 |
| Activate Ticket | Activate a ticket with no branch | 4 |
| Open Ticket Session | Open the ticket's session | 1 |

## Story: Collapse And Reset The Story Tree <!-- id:st-84vngk -->

### Evidence

| Source | Note |
|--------|------|
| `harness/design_canvas/.context/story-map.md` | the explorer's Collapse all and Reset buttons (`explorer.dc.html`) |

#### Scenario: Collapse all closes the tree to its epics <!-- id:sc-wctdfn -->

*Given* the story tree is open at ++Activate Ticket's first step++ <!-- id:st-5e6i9t -->  
*When* the Person collapses the whole story tree <!-- id:st-yqur3h -->  
*Then* the tree shows only its epics <!-- id:st-wy65wb -->

#### Scenario: Reset returns the tree to its first story <!-- id:sc-026ql0 -->

*Given* the story tree is open at ++Open Ticket Session's first step++ <!-- id:st-xldr0w -->  
*When* the Person resets the story tree <!-- id:st-7mzmmu -->  
*Then* the tree selects the first story's first step <!-- id:st-0q1ja7 -->

## Story: Keep The Selected Story In View <!-- id:st-6tt43t -->

### Evidence

| Source | Note |
|--------|------|
| `harness/design_canvas/.context/story-map.md` | the explorer scrolls the selected entry into view (`explorer.dc.html`) |

#### Scenario: The selected story scrolls into view <!-- id:sc-5roi0f -->

*Given* the story tree is longer than its panel <!-- id:st-567ctp -->  
*When* the selection moves to a story below the panel's edge <!-- id:st-xk6spi -->  
*Then* the selected story scrolls into view <!-- id:st-ojti9b -->

## Story: Copy A Request To Open A Story In Its File <!-- id:st-vfqaew -->

### Evidence

| Source | Note |
|--------|------|
| `harness/design_canvas/.context/story-map.md` | `copyOpenRequest` in `explorer.dc.html`; each story and scenario carries its `path:line` |

#### Scenario: The open request names the story's file and line <!-- id:sc-bpy2y1 -->

*Given* Activate Ticket's scenarios are in its scenarios file at line 12 <!-- id:st-lmu83w -->  
*When* the Person copies Activate Ticket's open request <!-- id:st-hpfxne -->  
*Then* the copied request names Activate Ticket's scenarios file and line 12 <!-- id:st-m4bo03 -->

#### Scenario: The open request of a scenario a story test in code writes names the line of its call <!-- id:sc-9bwnf5 -->

Observed (`cdd_guidance/practices/ux/model/claude_design/bookshop_explorer_spec.py`). Defect widget-6.

*Given* Pack Order's scenario Pack a paid order is written in ++pack_order_story.test.py++ by its `scenario` call <!-- id:st-tupa6a -->  
*When* the Person copies Pack a paid order's open request <!-- id:st-uxuql0 -->  
*Then* the copied request names ++pack_order_story.test.py++ and the line of that `scenario` call <!-- id:st-j8ehgk -->

#### Scenario: Each row of a scenario a shared story file and its screen spec both write opens its own file <!-- id:sc-lv6dov -->

Observed (`bookshop_explorer_spec.py`). Defect widget-6.

*Given* Cancel Order's scenario Cancel a submitted order is written in ++confirm-order.story.shared.ts++ and in ++confirm-order.story.ui.spec.ts++ <!-- id:st-aafb42 -->  
*When* the Person copies the open request of each of its two rows <!-- id:st-yw336b -->  
*Then* one request names ++confirm-order.story.shared.ts++ and the other ++confirm-order.story.ui.spec.ts++, each at the line of its call <!-- id:st-oaxg21 -->  
  *And* Cancel Order's own open request names ++confirm-order.story.shared.ts++ at its `story` call <!-- id:st-mmmab4 -->

## Story: Pick An Outline Scenario's Example <!-- id:st-lmiv33 -->

### Evidence

| Source | Note |
|--------|------|
| `harness/design_canvas/.context/story-map.md` | Intended (`claude_design.md` outline-rows): the explorer does not list example rows yet |

#### Scenario: Picking an example loads it on the design canvas screen <!-- id:sc-cgibgz -->

*Given* a scenario outline in the story tree has three examples <!-- id:st-icbbof -->  
*When* the Person picks the second example <!-- id:st-upnzp9 -->  
*Then* the design canvas screen loads the second example's values <!-- id:st-9erz2k -->
