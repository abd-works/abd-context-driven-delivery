---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Navigate The Story Tree

### Domain terms

- ++story tree++ — the story explorer's panel: epic, sub-epic, story, scenario and step, each collapsible.
- ++open request++ — text naming a story's or scenario's `path:line`, which an agent uses to open it in the file viewer.
- ++class box++ — a class's card opened from a domain term: its Language, Examples and Model, docked below the story explorer.
- ++dock++ — the strip along the bottom of the story explorer, below the screen and the story tree, that holds the class boxes side by side.

> In steps: ++example++ names a row of a table below; ${field} is a column of the scenario's Examples.

## Examples

### explorer links

| link | story | scenario | step |
| --- | --- | --- | --- |
| ++Activate Ticket's first step++ | Activate Ticket | Activate a ticket with no branch | 1 |
| ++Open Ticket Session's first step++ | Open Ticket Session | Open the ticket's session | 1 |

## Story: Open The Explorer At A Story, Scenario And Step

### Evidence

| Source | Note |
|--------|------|
| `harness/design_canvas/.context/story-map.md` | Open The Explorer At A Story, Scenario And Step (`explorer.dc.html`) |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario Outline: The explorer opens at the story, scenario and step it was sent to

*Given* checkout-flow's stories have design canvas screens  
*When* the Person opens the explorer at ${story}, scenario "${scenario}", step ${step}  
*Then* the story tree selects ${story} › ${scenario} › step ${step}  
  *And* the frame shows that step's design canvas screen

##### Examples

| story | scenario | step |
| --- | --- | --- |
| Activate Ticket | Activate a ticket with no branch | 1 |
| Activate Ticket | Activate a ticket with no branch | 4 |
| Open Ticket Session | Open the ticket's session | 1 |

## Story: Collapse And Reset The Story Tree

### Evidence

| Source | Note |
|--------|------|
| `harness/design_canvas/.context/story-map.md` | the explorer's Collapse all and Reset buttons (`explorer.dc.html`) |

#### Scenario: Collapse all closes the tree to its epics

*Given* the story tree is open at ++Activate Ticket's first step++  
*When* the Person collapses the whole story tree  
*Then* the tree shows only its epics

#### Scenario: Reset returns the tree to its first story

*Given* the story tree is open at ++Open Ticket Session's first step++  
*When* the Person resets the story tree  
*Then* the tree selects the first story's first step

## Story: Keep The Selected Story In View

### Evidence

| Source | Note |
|--------|------|
| `harness/design_canvas/.context/story-map.md` | the explorer scrolls the selected entry into view (`explorer.dc.html`) |

#### Scenario: The selected story scrolls into view

*Given* the story tree is longer than its panel  
*When* the selection moves to a story below the panel's edge  
*Then* the selected story scrolls into view

## Story: Copy A Request To Open A Story In Its File

### Evidence

| Source | Note |
|--------|------|
| `harness/design_canvas/.context/story-map.md` | `copyOpenRequest` in `explorer.dc.html`; each story and scenario carries its `path:line` |

#### Scenario: The open request names the story's file and line

*Given* Activate Ticket's scenarios are in its scenarios file at line 12  
*When* the Person copies Activate Ticket's open request  
*Then* the copied request names Activate Ticket's scenarios file and line 12

#### Scenario: The open request of a scenario a story test in code writes names the line of its call

Observed (`cdd_guidance/practices/ux/model/claude_design/bookshop_explorer_spec.py`). Defect widget-6.

*Given* Pack Order's scenario Pack a paid order is written in ++pack_order_story.test.py++ by its `scenario` call  
*When* the Person copies Pack a paid order's open request  
*Then* the copied request names ++pack_order_story.test.py++ and the line of that `scenario` call

#### Scenario: Each row of a scenario a shared story file and its screen spec both write opens its own file

Observed (`bookshop_explorer_spec.py`). Defect widget-6.

*Given* Cancel Order's scenario Cancel a submitted order is written in ++confirm-order.story.shared.ts++ and in ++confirm-order.story.ui.spec.ts++  
*When* the Person copies the open request of each of its two rows  
*Then* one request names ++confirm-order.story.shared.ts++ and the other ++confirm-order.story.ui.spec.ts++, each at the line of its call  
  *And* Cancel Order's own open request names ++confirm-order.story.shared.ts++ at its `story` call

## Story: Pick An Outline Scenario's Example

### Evidence

| Source | Note |
|--------|------|
| `harness/design_canvas/.context/story-map.md` | Intended (`claude_design.md` outline-rows): the explorer does not list example rows yet |

#### Scenario: Picking an example loads it on the design canvas screen

*Given* a scenario outline in the story tree has three examples  
*When* the Person picks the second example  
*Then* the design canvas screen loads the second example's values

## Story: Open A Step's Domain Term As Its Class Card

### Evidence

| Source | Note |
|--------|------|
| `cdd_guidance/practices/ux/model/claude_design/class_cards.py` | `ClassCard.from_section` reads the card from the class model section the term links to (commit 9a3cd7d28) |
| `cdd_guidance/practices/ux/model/claude_design/class_cards_spec.py` | exploratory-testing defect widget-7 |
| `.sessions/story-explorer-class-boxes-docked-below-with-examples/story-explorer-class-boxes-docked-below-with-examples.md` | the class box docks below the stories, as wide as a card, and can still be resized (requested 2026-11-29) |

#### Scenario: A step's domain term opens its class box docked below the story explorer

Observed (`cdd_guidance/practices/ux/model/claude_design/story_explorer_heavy_spec.py`; walked on pml-web's Choose Lines on 2026-11-29).

*Given* Add Book To Cart's step names the domain term ++Cart++, linked to the Cart heading of the bookshop's class model  
*When* the Person opens the term ++Cart++ in the step  
*Then* Cart's ++class box++ opens in the ++dock++ below the screen and the ++story tree++, 360px wide and 240px tall  
  *And* the step on show stays as it was

#### Scenario: Dragging the dock's divider resizes the class boxes

Observed (`story_explorer_heavy_spec.py`).

*Given* Cart's ++class box++ is open in the ++dock++, 240px tall  
*When* the Person drags the divider above the ++dock++ up 100px  
*Then* the ++dock++ is 340px tall, never taller than the window less 160px nor shorter than 80px

#### Scenario: A class card shows the model's words without their markdown marks

Observed (`class_cards_spec.py`). Defect widget-7: the card showed `**Cart** «Aggregate Root»` and `*Cart*`.

*Given* the bookshop's class model writes the Cart heading as `**Cart** «Aggregate Root»` and its lines with `*Cart*` and `**Lines.**`  
*When* the Person opens the term ++Cart++ in a step  
*Then* the card's title reads Cart «Aggregate Root»  
  *And* its lines read Cart and Lines. as plain words

## Story: Open More Class Boxes To The Right

### Evidence

| Source | Note |
|--------|------|
| `.sessions/story-explorer-class-boxes-docked-below-with-examples/story-explorer-class-boxes-docked-below-with-examples.md` | another term, or a class inside a box, opens the next box to the right, with no limit until the boxes reach the story explorer's right-hand edge (requested 2026-11-29) |
| `cdd_guidance/practices/ux/model/claude_design/story_explorer_heavy_spec.py` | the boxes open, stay once each, and close (observed) |

#### Scenario: Another term opens the next class box to the right

*Given* Cart's ++class box++ is open in the ++dock++  
*When* the Person opens the term ++Line++ in a step  
*Then* Line's ++class box++ opens to the right of Cart's  
  *And* opening ++Cart++ again leaves one Cart box where it is

#### Scenario: A class a box names opens its own box

*Given* Cart's ++class box++ names Line in its model  
*When* the Person opens Line inside Cart's box  
*Then* Line's ++class box++ opens to the right of Cart's, as it would from a step

#### Scenario: The boxes stop at the story explorer's right-hand edge

Observed (walked on pml-web's Choose Lines on 2026-11-29: ten boxes, 360px each, in a 1600px explorer).

*Given* the ++dock++ holds more ++class boxes++ than its width shows  
*When* the Person opens one more  
*Then* the boxes scroll inside the ++dock++ and the page stays as wide as the story explorer

#### Scenario: A box closes with its ×

*Given* Cart's and Line's ++class boxes++ are open  
*When* the Person closes Cart's box with its ×  
*Then* only Line's box stays in the ++dock++  
  *And* closing the last box closes the ++dock++

## Story: Read A Class Box's Language, Examples And Model

### Evidence

| Source | Note |
|--------|------|
| `.sessions/story-explorer-class-boxes-docked-below-with-examples/story-explorer-class-boxes-docked-below-with-examples.md` | the box has three sections, in order: Language, Examples, Model (requested 2026-11-29) |
| `test-area/pml-web/tests/story_tests/choose-lines/examples/choose_lines.examples.md` | each example table's header or first row links the class it holds examples of |

#### Scenario: A class box shows the class's language, its examples and its model in that order

*Given* the bookshop's class model writes Cart's definition above a rule and its members below it  
  *And* the bookshop's examples file has a cart table whose header links Cart  
*When* the Person opens the term ++Cart++ in a step  
*Then* Cart's ++class box++ shows Language, Examples and Model, in that order  
  *And* Language reads the definition and Model starts at the rule

#### Scenario: A class with no rule starts its model at its first member

*Given* the class model writes Line's definition and then `+ price: number`, with no rule  
*When* the Person opens the term ++Line++ in a step  
*Then* Line's Language reads the definition and its Model starts at `+ price: number`

## Story: Narrow A Class Box's Examples To What Was Picked

### Evidence

| Source | Note |
|--------|------|
| `.sessions/story-explorer-class-boxes-docked-below-with-examples/story-explorer-class-boxes-docked-below-with-examples.md` | a story shows all its examples; an outline's example, or a step with its own example, only that one (requested 2026-11-29) |
| `cdd_guidance/practices/ux/model/claude_design/story_explorer_heavy_spec.py` | each pick's examples (observed) |

#### Scenario Outline: A class box shows the examples of what the Person picked

*Given* Choose Plan's steps name the cart examples ++empty cart++ and the outline ${outline}'s rows  
*When* the Person picks ${picked} and opens the term ++Cart++  
*Then* Cart's ++class box++ shows ${examples}, ${scope}

##### Examples

| picked | examples | scope | outline |
| --- | --- | --- | --- |
| the story Choose Plan | empty cart, one line and two lines | in Choose Plan | Pick a cart |
| the outline's example two lines | two lines only | for two lines | Pick a cart |
| the step that says it is no longer an empty cart | empty cart only | in this step | Pick a cart |

#### Scenario: A step that names no example shows its story's, saying so

*Given* Choose Plan's first step names no cart example  
*When* the Person opens the term ++Cart++ in that step  
*Then* Cart's ++class box++ shows Choose Plan's cart examples, in Choose Plan, since this step names none
