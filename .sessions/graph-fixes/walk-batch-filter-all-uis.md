# Walk batch 5: Filter All UIs

Increment 1, epic *Interact With Generated Content Using Guidance Panel*, sub-epics *Filter All UIs By Stage And Fidelity*, *Filter All UIs By Format* and *Filter All UIs By Practice And Pattern*.
Answer each with **pass**, **fail** (and what you saw) or **can't check**.

Each check gives the scenario as it is written, then what to use on the real page, because the scenarios use the bookshop example, checkout-flow, which this repository does not hold.

**Page:** http://127.0.0.1:6173/ , served from commit 3fb53a1b0.  
**Set up once:** the Knowledge Graph and File Explorer on, Stories on and every other practice off, Discovery alone chosen.

## Stages: story Toggle Stages

### 5.1 Show every stage in the guidance panel, the chosen ones pressed

> *Given* checkout-flow's guidance selection has the stage Specification chosen  
> *When* the **Person** opens the guidance page on checkout-flow  
> *Then* the guidance panel draws the stages Discovery, Specification, Implementation and Hardening in that order, each with its mark  
> *And* only Specification is drawn pressed, filled orange  
> *When* the **Person** chooses the stage Implementation too in the guidance panel  
> *Then* Specification and Implementation are drawn pressed, as the session answers the press  

**On this page:** Open the page with one stage chosen, then press Implementation too.

**Status:**

### 5.2 Choose a second stage beside the first

> *Given* checkout-flow's guidance selection has the stage Discovery chosen  
> *When* the **Person** chooses the stage Specification too in the guidance panel  
> *Then* the guidance panel shows Discovery and Specification chosen  
> *And* the chat bar shows the fidelities story map, bounded context, scenarios and domain model  
> *And* scenarios and domain model are tinted, since checkout-flow stands in Discovery  

**On this page:** With Discovery alone chosen, press Specification. The chat bar's fidelities are not on this page; check the panel only.

**Status:**

### 5.3 Turn a stage off

> *Given* checkout-flow's guidance selection has the stages Discovery and Specification chosen  
> *When* the **Person** turns the stage Discovery off in the guidance panel  
> *Then* the guidance panel shows only Specification chosen  
> *And* the chat bar shows the fidelities scenarios and domain model  
> *But* not story map or bounded context  

**On this page:** With Discovery and Specification chosen, press Discovery off.

**Status:**

### 5.4 Turn the last stage off to show every stage

> *Given* checkout-flow's guidance selection has only the stage Specification chosen  
> *When* the **Person** turns the stage Specification off in the guidance panel  
> *Then* the guidance panel shows no stage chosen  
> *And* the chat bar shows the fidelities of every stage: story map, bounded context, scenarios and domain model, and those of Implementation and Hardening  

**On this page:** With Specification alone chosen, press it off.

**Status:**

### 5.5 A stage turned off no longer counts the violations of its fidelities' rules

> *Given* checkout-flow's guidance selection has the stages Discovery and Specification chosen, with Stories on  
> *And* checkout-flow's live graph holds 2 violations of the story map's rules, two epics that each hold a single child, and 1 of the scenarios' rules, a When no Then answers  
> *And* the Stories chip in the guidance panel counts 3 violations  
> *When* the **Person** turns the stage Specification off in the guidance panel  
> *Then* the Stories chip counts 2 violations, those of the story map's rules alone  
> *And* every pane leaves out the scenarios' rules, so none shows a callout of them  
> *When* the **Person** chooses the stage Specification again  
> *Then* the Stories chip counts 3 violations again, with no validate run  

**On this page:** With Discovery and Specification chosen, note the number on the Stories chip, whatever it is here. Press Specification off, then on again.

**Status:**

## What the panes show for the stages and practices chosen: story Show Only Chosen Stages And Fidelities In Every Open UI

### 5.6 Show only what the chosen stage writes in both panes

> *Given* checkout-flow's story Add Book is on the story map, with one scenario in its scenarios file  
> *When* the Person opens the guidance page with only Discovery chosen  
> *Then* the Knowledge Graph app shows the story Add Book  
> *But* no scenario and no step  
> *And* the File Explorer lists the story map and no file of the story tests  

**On this page:** Use the story *Toggle Formats* (under Filter All UIs By Format) for Add Book.

**Status:**

### 5.7 Turn Specification off while Implementation shows its story tests

> *Given* Discovery, Specification and Implementation are chosen, so the Knowledge Graph app shows the scenario Add one book of Add Book's scenarios file and Remove the only book of Remove Book's story test  
> *When* the Person turns Specification off in the guidance panel  
> *Then* the Knowledge Graph app no longer shows Add one book, and still shows Remove the only book under Remove Book  

**On this page:** Use *Toggle Formats*: its scenarios file gives its scenarios in Specification, its Python story test gives them in Implementation. Have markdown and code both on.

**Status:**

### 5.8 Turn Implementation off while Specification shows its scenarios

> *Given* Discovery, Specification and Implementation are chosen  
> *When* the Person turns Implementation off in the guidance panel  
> *Then* the Knowledge Graph app no longer shows Remove the only book, and still shows Add one book under Add Book  

**On this page:** Same story.

**Status:**

### 5.9 Show only what a stage writes, under the stories it is of

> *Given* only Discovery is chosen, so the Knowledge Graph app shows the stories alone  
> *When* the Person turns Implementation on and Discovery off in the guidance panel  
> *Then* the Knowledge Graph app shows Remove the only book under its story Remove Book and its epics  

**On this page:** Same story.

**Status:**

### 5.10 Show no node of a code file while markdown alone is chosen

> *Given* Discovery, Specification and Implementation are chosen, with the markdown and code formats on  
> *When* the Person turns the code format off in the guidance panel, leaving markdown alone  
> *Then* the Knowledge Graph app shows Add one book and not Remove the only book  

**On this page:** Same story.

**Status:**

### 5.11 A practice turned off leaves the Knowledge Graph app

> *Given* the Knowledge Graph app shows checkout-flow's graph with Stories and Clean Engineering on  
> *When* the Person turns Clean Engineering off  
> *Then* the Knowledge Graph app holds only the Stories tree  
> *And* the file list, switched back, lists only story-map.md  

**On this page:** Turn CE (Clean Engineering) on beside Stories, wait for its tree, then turn it off.

**Status:**

### 5.12 Every practice turned off leaves the Knowledge Graph app with no tree

> *Given* the Knowledge Graph app shows checkout-flow's graph  
> *When* the Person turns every practice off  
> *Then* the Knowledge Graph app holds no tree, since no practice reads the files listed  
> *But* shows no failure  

**On this page:** Turn every practice off. Turn Stories on again afterwards.

**Status:**

### 5.13 The Changed button keeps only the nodes of changed files

> *Given* the Knowledge Graph app shows checkout-flow's graph with Clean Engineering on  
> *When* the Person narrows the files to those the branch changed  
> *Then* the Clean Engineering tree holds Ticket and its operations  
> *But* not Board, since board.py is unchanged on the branch  

**On this page:** With CE on, press the control that narrows the files to those changed on the branch.

**Status:**

## Formats: stories Show Only Chosen Formats In Every Open UI and Toggle Formats

### 5.14 Show only the files of the format chosen in every open pane

> *Given* checkout-flow's story map is written in markdown, *.context/story-map.md*, and in drawio, *.context/story-map.drawio*  
> *And* the File Explorer and the Knowledge Graph app are open, with the markdown and diagram formats chosen  
> *When* the **Person** turns the diagram format off in the guidance panel  
> *Then* the File Explorer lists *story-map.md*  
> *But* not *story-map.drawio*  
> *And* the Knowledge Graph app holds only the nodes read from *story-map.md*  

**On this page:** Use this repository's `.context/story-map.md` and `.context/story-map.drawio`, with Discovery chosen.

**Status:**

### 5.15 Turn a format back on to show its files again

> *Given* the File Explorer lists *story-map.md* and not *story-map.drawio*, with only the markdown format chosen  
> *When* the **Person** turns the diagram format on in the guidance panel  
> *Then* the File Explorer lists *story-map.md* and *story-map.drawio*  

**On this page:** Follows the check before.

**Status:**

### 5.16 Open a pane on the formats already chosen

> *Given* only the markdown format is chosen for checkout-flow  
> *But* the File Explorer pane is off  
> *When* the **Person** turns the File Explorer pane on  
> *Then* the File Explorer lists *story-map.md*  
> *But* not *story-map.drawio*  

**On this page:** With markdown alone chosen, turn the File Explorer pane off and on from the panel.

**Status:**

### 5.17 Make one chosen format the master

> *Given* checkout-flow's session works on Stories in Discovery, with the diagram and markdown chips chosen and the diagram the master, Discovery's own  
> *When* the Person presses the markdown chip on the guidance panel  
> *Then* the markdown chip shows Master and the diagram chip shows On  

**On this page:** Make the Knowledge Graph the parent first, so that one format at a time is the master.

**Status:**

### 5.18 Set off the master that a chosen stage does not offer

> *Given* checkout-flow's session works on Stories in Discovery and Implementation, with the markdown and code chips chosen and code made the master, which Discovery's story map does not offer  
> *And* the code chip shows Master  
> *When* the Person presses the code chip on the guidance panel  
> *Then* the code chip shows Off  

**On this page:** This is the fix for 4.2, "cant toggle code off".

**Status:**

## Patterns: story Toggle Practices And Patterns

### 5.19 A pattern turned on in the guidance panel shows in every pane

> *Given* the guidance page is open on checkout-flow's session with no pattern on  
> *When* the Person presses LERN beside the panes' buttons of the guidance panel  
> *Then* Ticket in ticket.ts carries LERN's Domain tier rules in the Knowledge Graph app and in the File Explorer's graph  
> *And* the chat bar's LERN chip shows on  

**On this page:** Turn CE on. Press *Lern domain driven* beside the panes' buttons, then open a TypeScript class and a Python class in the Knowledge Graph and read their rules.

**Status:**

### 5.20 An overlay taken off leaves the Knowledge Graph app

> *Given* the Knowledge Graph app shows checkout-flow's graph with LERN applied  
> *When* the Person takes LERN off the session  
> *Then* the LERN rules on Ticket in ticket.ts leave the Knowledge Graph app  
> *And* the chat bar's LERN chip shows off  

**On this page:** Press *Lern domain driven* off again.

**Status:**

## Left out of this batch

- *Keep two stage presses made at the same moment* and *Keep two format presses made at the same moment*: they need two chats pressing at once; story tests cover them.
- *Choose a stage beside the one the ticket stands in before any stage was chosen*: needs a session that has never chosen a stage.
- *Refuse a format press no chip stands for*, *Start a format chosen by its chip where the change log stands*, *Pass the edits another fidelity wrote in the same story test*: nothing to press on the page.
- The scenarios that press a chip or a dot on the chat bar, the Files app's own practice toggles, the design canvas scenarios, and *A pattern is turned on by its folder* with its refusal.
