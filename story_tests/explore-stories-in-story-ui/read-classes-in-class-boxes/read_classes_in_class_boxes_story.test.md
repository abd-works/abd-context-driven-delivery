---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Read Classes In Class Boxes <!-- id:ep-8id69f -->

### Domain terms

- ++story tree++ — the story explorer's panel: epic, sub-epic, story, scenario and step, each collapsible.
- ++class box++ — a class's card opened from a domain term: its Language, Examples and Model, docked below the story explorer.
- ++dock++ — the strip along the bottom of the story explorer, below the screen and the story tree, that holds the class boxes side by side.

> In steps: ++example++ names a row of a table below; ${field} is a column of the scenario's Examples.

## Story: Open A Step's Domain Term As Its Class Card <!-- id:st-bpy11z -->

### Evidence

| Source | Note |
|--------|------|
| `cdd_guidance/practices/ux/model/claude_design/class_cards.py` | `ClassCards` reads the card from the knowledge graph: the class a step's term `names` or whose operation it `invokes`, its `description` and its members by `concept` (card d474cb9d8580) |
| `cdd_guidance/practices/ux/model/claude_design/class_cards_spec.py` | exploratory-testing defect widget-7 |
| `.sessions/story-explorer-class-boxes-docked-below-with-examples/story-explorer-class-boxes-docked-below-with-examples.md` | the class box docks below the stories, as wide as a card, and can still be resized (requested 2026-11-29) |

#### Scenario: A step's domain term opens its class box docked below the story explorer <!-- id:sc-c5nmx6 -->

Observed (`cdd_guidance/practices/ux/model/claude_design/story_explorer_heavy_spec.py`; walked on pml-web's Choose Lines on 2026-11-29).

*Given* Add Book To Cart's step names the domain term Cart, linked to the Cart heading of the bookshop's class model <!-- id:st-0cfsr8 -->  
*When* the Person opens the term Cart in the step <!-- id:st-r7hm2b -->  
*Then* Cart's ++class box++ opens in the ++dock++ below the screen and the ++story tree++, 360px wide and 240px tall <!-- id:st-gq492p -->  
  *And* the step on show stays as it was <!-- id:st-7r78y3 -->

#### Scenario: Dragging the dock's divider resizes the class boxes <!-- id:sc-r2xcr1 -->

Observed (`story_explorer_heavy_spec.py`).

*Given* Cart's ++class box++ is open in the ++dock++, 240px tall <!-- id:st-wy6h2b -->  
*When* the Person drags the divider above the ++dock++ up 100px <!-- id:st-gtj3i8 -->  
*Then* the ++dock++ is 340px tall, never taller than the window less 160px nor shorter than 80px <!-- id:st-qeg4zy -->

#### Scenario: A class card shows the model's words without their markdown marks <!-- id:sc-nd25ba -->

Observed (`class_cards_spec.py`). Defect widget-7: the card showed `**Cart** «Aggregate Root»` and `*Cart*`.

*Given* the bookshop's class model writes the Cart heading as `**Cart** «Aggregate Root»` and its lines with `*Cart*` and `**Lines.**` <!-- id:st-r4y1f0 -->  
*When* the Person opens the term Cart in a step <!-- id:st-p5q03o -->  
*Then* the card's title reads Cart «Aggregate Root» <!-- id:st-w98h67 -->  
  *And* its lines read Cart and Lines. as plain words <!-- id:st-h4etog -->

#### Scenario: A step's term opens the class its own link names

Observed (`class_cards_spec.py`, `read-classes-in-class-boxes.story.ui_e2e_spec.py`). Defect pike-03: a step linking cart to Line opened Cart's box, because more steps link the word to Cart. Decided: a term opens the class its own link edge names, never a class found by its words.

*Given* two steps link the word cart to Cart and a third step links cart to Line  
*When* the Person opens the term cart in the third step  
*Then* Line's ++class box++ opens, and no box of Cart  
  *And* the word cart said in a step without a link is plain words that open no box

## Story: Open More Class Boxes To The Right <!-- id:st-ahghqt -->

### Evidence

| Source | Note |
|--------|------|
| `.sessions/story-explorer-class-boxes-docked-below-with-examples/story-explorer-class-boxes-docked-below-with-examples.md` | another term, or a class inside a box, opens the next box to the right, with no limit until the boxes reach the story explorer's right-hand edge (requested 2026-11-29) |
| `cdd_guidance/practices/ux/model/claude_design/story_explorer_heavy_spec.py` | the boxes open, stay once each, and close (observed) |

#### Scenario: Another term opens the next class box to the right <!-- id:sc-brnx81 -->

*Given* Cart's ++class box++ is open in the ++dock++ <!-- id:st-vf7x8p -->  
*When* the Person opens the term Line in a step <!-- id:st-qtxa54 -->  
*Then* Line's ++class box++ opens to the right of Cart's <!-- id:st-7jxfwo -->  
  *And* opening Cart again leaves one Cart box where it is <!-- id:st-ba0pit -->

#### Scenario: A class a box names opens its own box <!-- id:sc-5buecp -->

*Given* Cart's ++class box++ names Line in its model <!-- id:st-btsbod -->  
*When* the Person opens Line inside Cart's box <!-- id:st-yx1zn6 -->  
*Then* Line's ++class box++ opens to the right of Cart's, as it would from a step <!-- id:st-8pxp9k -->

#### Scenario: A class two associations from the step opens its own box

Found in exploratory testing (pike-01, 2026-12-05): a chain of associated classes stopped after one box.

*Given* Line's ++class box++, opened from Cart's, names Subscription in its model  
*When* the Person opens Subscription inside Line's box  
*Then* Subscription's ++class box++ opens to the right of Line's, however many associations it lies from the step

#### Scenario: A box whose class has a long name keeps its close mark in sight

Found in exploratory testing (pike-02, 2026-12-05): a long unbroken class name pushed the × out of the box.

*Given* a class whose name is longer than a ++class box++ is wide  
*When* the Person opens its box  
*Then* the box's close mark lies inside the box  
  *And* the name wraps inside the box, which does not scroll sideways

#### Scenario: The boxes stop at the story explorer's right-hand edge <!-- id:sc-tlvm4i -->

Observed (walked on pml-web's Choose Lines on 2026-11-29: ten boxes, 360px each, in a 1600px explorer).

*Given* the ++dock++ holds more ++class boxes++ than its width shows <!-- id:st-u383xw -->  
*When* the Person opens one more <!-- id:st-5vekwi -->  
*Then* the boxes scroll inside the ++dock++ and the page stays as wide as the story explorer <!-- id:st-7azh5n -->

#### Scenario: A box opened past the dock's edge scrolls into sight

Found in exploratory testing (pike-04, 2026-12-05): once the dock was full, a new box opened out of sight and the click seemed to do nothing.

*Given* Cart's ++class box++ fills most of the ++dock++  
*When* the Person opens the term Line in a step  
*Then* the ++dock++ scrolls to show Line's box  
  *And* opening Cart again scrolls back to its box, where it is

#### Scenario: A box closes with its × <!-- id:sc-cddbht -->

*Given* Cart's and Line's ++class boxes++ are open <!-- id:st-m70u26 -->  
*When* the Person closes Cart's box with its × <!-- id:st-hlwo6k -->  
*Then* only Line's box stays in the ++dock++ <!-- id:st-edkbb3 -->  
  *And* closing the last box closes the ++dock++ <!-- id:st-xujti8 -->

## Story: Read A Class Box's Language, Examples And Model <!-- id:st-2af32g -->

### Evidence

| Source | Note |
|--------|------|
| `.sessions/story-explorer-class-boxes-docked-below-with-examples/story-explorer-class-boxes-docked-below-with-examples.md` | the box has three sections, in order: Language, Examples, Model (requested 2026-11-29) |
| `cdd_guidance/practices/ux/model/claude_design/example_tables.py` | a class's examples are those that demonstrate it on the knowledge graph, an example a step writes beside a linked term (card d474cb9d8580) |

#### Scenario: A class box shows the class's language, its examples and its model in that order <!-- id:sc-pmtmla -->

*Given* the bookshop's class model writes Cart's definition above a rule and its members below it <!-- id:st-pbrgmc -->  
  *And* a step writes the cart examples beside a linked cart, so they demonstrate Cart <!-- id:st-tvac1u -->  
*When* the Person opens the term Cart in a step <!-- id:st-2dij9x -->  
*Then* Cart's ++class box++ shows Language, Examples and Model, in that order <!-- id:st-wq9anq -->  
  *And* Language reads the definition and Model starts at the members below the rule <!-- id:st-k5amza -->

#### Scenario: A class box's model gathers the members under the concept each serves <!-- id:sc-nxj5hi -->

*Given* the domain model writes Cart's add and lines under the concept Lines <!-- id:st-2gtalh -->  
*When* the Person opens the term Cart in a step <!-- id:st-gycgrs -->  
*Then* Cart's Model shows Lines, holding add and lines in the order the model writes them <!-- id:st-crvi4x -->

## Story: Narrow A Class Box's Examples To What Was Picked <!-- id:st-rb14se -->

### Evidence

| Source | Note |
|--------|------|
| `.sessions/story-explorer-class-boxes-docked-below-with-examples/story-explorer-class-boxes-docked-below-with-examples.md` | a story shows all its examples; an outline's example, or a step with its own example, only that one (requested 2026-11-29) |
| `cdd_guidance/practices/ux/model/claude_design/story_explorer_heavy_spec.py` | each pick's examples (observed) |

#### Scenario Outline: A class box shows the examples of what the Person picked <!-- id:sc-3r5qlj -->

*Given* Choose Plan's steps name the cart examples ++empty cart++ and the outline ${outline}'s rows <!-- id:st-mhsp6x -->  
*When* the Person picks ${picked} and opens the term Cart <!-- id:st-n6b4u3 -->  
*Then* Cart's ++class box++ shows ${examples}, ${scope} <!-- id:st-5segcj -->

##### Examples

| picked | examples | scope | outline |
| --- | --- | --- | --- |
| the story Choose Plan | empty cart, one line and two lines | in Choose Plan | Pick a cart |
| the outline's example two lines | two lines only | for two lines | Pick a cart |
| the step that links Cart before empty cart | empty cart only | in this step | Pick a cart |

#### Scenario: A step that names no example shows its story's, saying so <!-- id:sc-6bk3lr -->

*Given* Choose Plan's first step names no cart example <!-- id:st-whqmz3 -->  
*When* the Person opens the term Cart in that step <!-- id:st-skwz1u -->  
*Then* Cart's ++class box++ shows Choose Plan's cart examples, in Choose Plan, since this step names none <!-- id:st-ghjm4k -->

#### Scenario: A row of the class's table that a Then names after its linked term shows in that Then

Found in exploratory testing (pike-06, 2026-12-05): a row of a table whose heading links the class never showed, and a Then showed its Given's row "in this step". Since the 1.3.0 requirement that no link is made by matching words (card b545ee4ea36a), a step names a row only straight after a domain term it links.

*Given* Upgrade Device's device table, whose heading links the class Device, holds old phone and new phone, and its Given writes old phone beside the term device  
*When* the Person opens the term device in the Then that writes new phone straight after it  
*Then* Device's ++class box++ shows new phone only, in this step  
  *And* picking the story shows both old phone and new phone
  *And* a table whose heading only says Device, with no link, shows in no box

#### Scenario: Reset takes the open class boxes back to the first step

Found in exploratory testing (pike-07, 2026-12-05): after Reset the boxes still said "in this step" for a step no longer on show, with its outline row filter lost.

*Given* Cart's ++class box++ shows the outline Pick a cart's row two lines, in this step  
*When* the Person presses Reset  
*Then* Cart's box shows the examples of the first step on show, in Choose Plan, since this step names none

## Story: Narrow A Class Box's Model To What Was Picked <!-- id:st-5l5vku -->

### Evidence

| Source | Note |
|--------|------|
| the pml-web chat's request (2026-12-01) | a filter toggle: when on, each class box shows only the data and operations the story or step clicked uses; when off, everything |
| `cdd_guidance/practices/ux/model/claude_design/story_explorer_heavy_spec.py` | the filter on and off (observed) |
| defect 8b, card 79c88855a67f (2026-12-06) | the 1.3.0 requirement that no link is made by matching names or words: the filter keeps the members the steps in scope invoke or read, the examples in scope read, and those typed by a class a heading of those examples links, from the graph's edges, never a member's name found in a step's words |

#### Scenario: With the filter on, a class box shows only the members the picked step uses <!-- id:sc-eg5902 -->

*Given* Choose Plan's first step group is realized as Catalog.open, Plan.list and Cart.add <!-- id:st-0jvfq6 -->  
*When* the Person picks that step, opens the term Cart and switches the filter to in scope only <!-- id:st-5baaee -->  
*Then* Cart's ++class box++ shows only its member add <!-- id:st-4kq3v7 -->  

#### Scenario: With the filter on, a step that uses none of a class's members says so <!-- id:sc-xvzsna -->

*Given* Choose Plan's Then steps name the line but call none of its members <!-- id:st-tz4m5x -->  
*When* the Person picks those steps with the filter on <!-- id:st-xrxv1x -->  
*Then* Line's ++class box++ shows no member, saying no member of Line is used in this step <!-- id:st-vnusmi -->  

#### Scenario: With the filter off, a class box shows every member <!-- id:sc-ghtn10 -->

*Given* the filter was switched to in scope only <!-- id:st-62e03o -->  
*When* the Person switches it off again <!-- id:st-7bvkwp -->  
*Then* Cart's ++class box++ shows every member of its model <!-- id:st-zdeluc -->  

## Story: Fold A Class Box's Sections, Concepts And Members <!-- id:st-91exwz -->

### Evidence

| Source | Note   
|--------|------  
| `.sessions/story-explorer-class-boxes-docked-below-with-examples/story-explorer-class-boxes-docked-below-with-examples.md` | the sections need to be collapsible; every concept and each operation or attribute expandable and collapsible (requested 2026-11-29)   
| `cdd_guidance/practices/ux/model/claude_design/explorer.dc.html` | `foldSection`, and the `concept` and `member` fold keys of each box (observed, walked on pml-web's Choose Lines on 2026-11-29)   

#### Scenario: A class box's section folds and unfolds by its heading <!-- id:sc-2oj0qq -->

*Given* Cart's ++class box++ shows Language, Examples and Model, each open <!-- id:st-htr04d -->  
*When* the Person picks the Examples heading <!-- id:st-qkmd3g -->  
*Then* the Examples section folds to its heading, marked ▸ <!-- id:st-v2rhuw -->  
  *And* picking it again opens it, marked ▾ <!-- id:st-jahh8m -->

#### Scenario: A concept of the model folds and unfolds by its heading <!-- id:sc-iqxaea -->

*Given* Cart's model has the concepts Lines, Price and Voucher, each open <!-- id:st-sne18z -->  
*When* the Person picks the Lines heading <!-- id:st-j8wojm -->  
*Then* Lines folds to its heading and Price and Voucher stay open <!-- id:st-v0i8fi -->

#### Scenario: A member starts folded to its line and unfolds to the notes under it <!-- id:sc-dqmdme -->

*Given* Cart's model writes `+ addLine(plan: Plan): Line` with a call and a note set in under it <!-- id:st-4qb00h -->  
*When* the Person opens Cart's ++class box++ <!-- id:st-du3gcu -->  
*Then* addLine shows its line alone, marked ▸ <!-- id:st-gully1 -->  
  *And* picking addLine shows the call and the note under it, marked ▾ <!-- id:st-awcs0y -->  
  *And* a member with nothing set in under it has no mark <!-- id:st-pc2s1h -->

## Story: Drag A Class Box Wider Or Narrower <!-- id:st-upl5yh -->

### Evidence

| Source | Note   
|--------|------  
| `.sessions/story-explorer-class-boxes-docked-below-with-examples/story-explorer-class-boxes-docked-below-with-examples.md` | we need to be able to drag to expand the horizontal size of a card (requested 2026-11-29)   
| `cdd_guidance/practices/ux/model/claude_design/explorer.dc.html` | `startBoxResize`: the handle on a box's right-hand edge, no narrower than 240px (observed)   

#### Scenario: Dragging a class box's right-hand edge sets its width <!-- id:sc-9p0v6l -->

*Given* Cart's ++class box++ is open in the ++dock++, 360px wide <!-- id:st-q3rttc -->  
*When* the Person drags the box's right-hand edge 140px to the right <!-- id:st-4bxirt -->  
*Then* Cart's box is 500px wide and the boxes to its right move along <!-- id:st-n10ne1 -->  
  *And* dragging it left stops at 240px <!-- id:st-joctqf -->

#### Scenario: Dragging a class box's edge past the dock stops at the dock's width

Found in exploratory testing (pike-05, 2026-12-05): a box dragged to 3240px in a 1600px dock, its edge out of reach, and kept that width when opened again.

*Given* Cart's ++class box++ is open in the ++dock++  
*When* the Person drags the box's right-hand edge far past the ++dock++'s right-hand edge  
*Then* the box is no wider than the ++dock++, its edge in sight  
  *And* a box closed and opened again comes back 360px wide

## Story: Read A Class's Model In One Section For Each Concept <!-- id:st-uz3x9i -->

### Evidence

| Source | Note   
|--------|------  
| `.sessions/story-explorer-class-boxes-docked-below-with-examples/story-explorer-class-boxes-docked-below-with-examples.md` | group Cart by concept, all the Line members together; one section per concept, properties and operations merged (requested 2026-11-29)   
| `cdd_guidance/practices/clean_engineering/model/markdown/class_card.py` | a `// Lines` line at the start of a line opens a concept's section; a class with one concept writes none (commits 99ed0c724, 38f71fe72)   

#### Scenario: A class box shows each concept's properties and operations together <!-- id:sc-0ct2bk -->

*Given* pml-web's domain model gathers Cart's members under `// Lines`, `// Price` and `// Voucher` <!-- id:st-vawqyp -->  
*When* the Person opens the term Cart in a step <!-- id:st-gejo72 -->  
*Then* Cart's Model shows a section for Lines, Price and Voucher, in that order <!-- id:st-0equtt -->  
  *And* each section holds its concept's properties and then its operations, with no rule between them <!-- id:st-4pgxki -->

#### Scenario: A class whose members serve one concept shows no concept heading <!-- id:sc-o8hy5b -->

*Given* the bookshop's Cart aggregate writes its Line's members with no `//` heading, since they all serve one concept <!-- id:st-u2gvzx -->  
*When* the Person opens the term Line in a step <!-- id:st-9lta92 -->  
*Then* Line's Model shows its members in one section with no heading <!-- id:st-p77q49 -->
