---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Read Classes In Class Boxes

### Domain terms

- ++story tree++ — the story explorer's panel: epic, sub-epic, story, scenario and step, each collapsible.
- ++class box++ — a class's card opened from a domain term: its Language, Examples and Model, docked below the story explorer.
- ++dock++ — the strip along the bottom of the story explorer, below the screen and the story tree, that holds the class boxes side by side.

> In steps: ++example++ names a row of a table below; ${field} is a column of the scenario's Examples.

## Story: Open A Step's Domain Term As Its Class Card

### Evidence

| Source | Note |
|--------|------|
| `cdd_guidance/practices/ux/model/claude_design/class_cards.py` | `ClassCards` reads the card from the knowledge graph: the class a step's term `names` or whose operation it `invokes`, its `description` and its members by `concept` (card d474cb9d8580) |
| `cdd_guidance/practices/ux/model/claude_design/class_cards_spec.py` | exploratory-testing defect widget-7 |
| `.sessions/story-explorer-class-boxes-docked-below-with-examples/story-explorer-class-boxes-docked-below-with-examples.md` | the class box docks below the stories, as wide as a card, and can still be resized (requested 2026-11-29) |

#### Scenario: A step's domain term opens its class box docked below the story explorer

Observed (`cdd_guidance/practices/ux/model/claude_design/story_explorer_heavy_spec.py`; walked on pml-web's Choose Lines on 2026-11-29).

*Given* Add Book To Cart's step names the domain term Cart, linked to the Cart heading of the bookshop's class model  
*When* the Person opens the term Cart in the step  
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
*When* the Person opens the term Cart in a step  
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
*When* the Person opens the term Line in a step  
*Then* Line's ++class box++ opens to the right of Cart's  
  *And* opening Cart again leaves one Cart box where it is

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
| `cdd_guidance/practices/ux/model/claude_design/example_tables.py` | a class's examples are those that demonstrate it on the knowledge graph, an example a step writes beside a linked term (card d474cb9d8580) |

#### Scenario: A class box shows the class's language, its examples and its model in that order

*Given* the bookshop's class model writes Cart's definition above a rule and its members below it  
  *And* a step writes the cart examples beside a linked cart, so they demonstrate Cart  
*When* the Person opens the term Cart in a step  
*Then* Cart's ++class box++ shows Language, Examples and Model, in that order  
  *And* Language reads the definition and Model starts at the members below the rule

#### Scenario: A class box's model gathers the members under the concept each serves

*Given* the domain model writes Cart's add and lines under the concept Lines  
*When* the Person opens the term Cart in a step  
*Then* Cart's Model shows Lines, holding add and lines in the order the model writes them

## Story: Narrow A Class Box's Examples To What Was Picked

### Evidence

| Source | Note |
|--------|------|
| `.sessions/story-explorer-class-boxes-docked-below-with-examples/story-explorer-class-boxes-docked-below-with-examples.md` | a story shows all its examples; an outline's example, or a step with its own example, only that one (requested 2026-11-29) |
| `cdd_guidance/practices/ux/model/claude_design/story_explorer_heavy_spec.py` | each pick's examples (observed) |

#### Scenario Outline: A class box shows the examples of what the Person picked

*Given* Choose Plan's steps name the cart examples ++empty cart++ and the outline ${outline}'s rows  
*When* the Person picks ${picked} and opens the term Cart  
*Then* Cart's ++class box++ shows ${examples}, ${scope}

##### Examples

| picked | examples | scope | outline |
| --- | --- | --- | --- |
| the story Choose Plan | empty cart, one line and two lines | in Choose Plan | Pick a cart |
| the outline's example two lines | two lines only | for two lines | Pick a cart |
| the step that says it is no longer an empty cart | empty cart only | in this step | Pick a cart |

#### Scenario: A step that names no example shows its story's, saying so

*Given* Choose Plan's first step names no cart example  
*When* the Person opens the term Cart in that step  
*Then* Cart's ++class box++ shows Choose Plan's cart examples, in Choose Plan, since this step names none

## Story: Narrow A Class Box's Model To What Was Picked

### Evidence

| Source | Note |
|--------|------|
| the pml-web chat's request (2026-12-01) | a filter toggle: when on, each class box shows only the data and operations the story or step clicked uses; when off, everything |
| `cdd_guidance/practices/ux/model/claude_design/story_explorer_heavy_spec.py` | the filter on and off (observed) |

#### Scenario: With the filter on, a class box shows only the members the picked step uses

*Given* Choose Plan's first step group is realized as Catalog.open, Plan.list and Cart.add  
*When* the Person picks that step, opens the term Cart and switches the filter to in scope only  
*Then* Cart's ++class box++ shows only its member add  

#### Scenario: With the filter on, a step that uses none of a class's members says so

*Given* Choose Plan's Then steps name the line but call none of its members  
*When* the Person picks those steps with the filter on  
*Then* Line's ++class box++ shows no member, saying no member of Line is used in this step  

#### Scenario: With the filter off, a class box shows every member

*Given* the filter was switched to in scope only  
*When* the Person switches it off again  
*Then* Cart's ++class box++ shows every member of its model  

## Story: Fold A Class Box's Sections, Concepts And Members

### Evidence

| Source | Note   
|--------|------  
| `.sessions/story-explorer-class-boxes-docked-below-with-examples/story-explorer-class-boxes-docked-below-with-examples.md` | the sections need to be collapsible; every concept and each operation or attribute expandable and collapsible (requested 2026-11-29)   
| `cdd_guidance/practices/ux/model/claude_design/explorer.dc.html` | `foldSection`, and the `concept` and `member` fold keys of each box (observed, walked on pml-web's Choose Lines on 2026-11-29)   

#### Scenario: A class box's section folds and unfolds by its heading

*Given* Cart's ++class box++ shows Language, Examples and Model, each open  
*When* the Person picks the Examples heading  
*Then* the Examples section folds to its heading, marked ▸  
  *And* picking it again opens it, marked ▾

#### Scenario: A concept of the model folds and unfolds by its heading

*Given* Cart's model has the concepts Lines, Price and Voucher, each open  
*When* the Person picks the Lines heading  
*Then* Lines folds to its heading and Price and Voucher stay open

#### Scenario: A member starts folded to its line and unfolds to the notes under it

*Given* Cart's model writes `+ addLine(plan: Plan): Line` with a call and a note set in under it  
*When* the Person opens Cart's ++class box++  
*Then* addLine shows its line alone, marked ▸  
  *And* picking addLine shows the call and the note under it, marked ▾  
  *And* a member with nothing set in under it has no mark

## Story: Drag A Class Box Wider Or Narrower

### Evidence

| Source | Note   
|--------|------  
| `.sessions/story-explorer-class-boxes-docked-below-with-examples/story-explorer-class-boxes-docked-below-with-examples.md` | we need to be able to drag to expand the horizontal size of a card (requested 2026-11-29)   
| `cdd_guidance/practices/ux/model/claude_design/explorer.dc.html` | `startBoxResize`: the handle on a box's right-hand edge, no narrower than 240px (observed)   

#### Scenario: Dragging a class box's right-hand edge sets its width

*Given* Cart's ++class box++ is open in the ++dock++, 360px wide  
*When* the Person drags the box's right-hand edge 140px to the right  
*Then* Cart's box is 500px wide and the boxes to its right move along  
  *And* dragging it left stops at 240px

## Story: Read A Class's Model In One Section For Each Concept

### Evidence

| Source | Note   
|--------|------  
| `.sessions/story-explorer-class-boxes-docked-below-with-examples/story-explorer-class-boxes-docked-below-with-examples.md` | group Cart by concept, all the Line members together; one section per concept, properties and operations merged (requested 2026-11-29)   
| `cdd_guidance/practices/clean_engineering/model/markdown/class_card.py` | a `// Lines` line at the start of a line opens a concept's section; a class with one concept writes none (commits 99ed0c724, 38f71fe72)   

#### Scenario: A class box shows each concept's properties and operations together

*Given* pml-web's domain model gathers Cart's members under `// Lines`, `// Price` and `// Voucher`  
*When* the Person opens the term Cart in a step  
*Then* Cart's Model shows a section for Lines, Price and Voucher, in that order  
  *And* each section holds its concept's properties and then its operations, with no rule between them

#### Scenario: A class whose members serve one concept shows no concept heading

*Given* the bookshop's Cart aggregate writes its Line's members with no `//` heading, since they all serve one concept  
*When* the Person opens the term Line in a step  
*Then* Line's Model shows its members in one section with no heading
