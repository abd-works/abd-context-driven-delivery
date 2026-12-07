---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Show UX Screens In The Story Explorer

### Domain terms

- ++design canvas screen++ — an artboard on the Claude Design canvas, drawn in the explorer's frame through `dc-import`.
- ++screenshot++ — a captured image of a screen, used when no design canvas screen runs for a step.

> In steps: ${field} is a column of the scenario's Examples.

## Examples

### which screen a step shows

| step has | its scenario has | its story has | frame shows |
| --- | --- | --- | --- |
| its own design canvas screen | any | any | the step's design canvas screen |
| none | a design canvas screen | any | the scenario's design canvas screen |
| none | none | a design canvas screen | the story's design canvas screen |
| none | none | none, but a screenshot | the screenshot |

## Story: Show Design Canvas Screen As Explorer Frame <!-- id:st-q05igl -->

### Evidence

| Source | Note |
|--------|------|
| `harness/design_canvas/.context/story-map.md` | Display Live Scenario Screen In Explorer (`_imports` in `nodes.py`) |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario: The design canvas artboard fills the explorer's frame <!-- id:sc-l2qlcf -->

*Given* Activate Ticket's CDD Kanban screen is an artboard on the design canvas <!-- id:st-8rh64q -->  
*When* the story explorer opens on Activate Ticket <!-- id:st-bffrfd -->  
*Then* the CDD Kanban design canvas artboard fills the explorer's frame <!-- id:st-l4byk9 -->  
  *And* it runs live, with its own buttons working <!-- id:st-8r982h -->

## Story: Choose The Screen For A Step <!-- id:st-qj98x5 -->

### Evidence

| Source | Note |
|--------|------|
| `harness/design_canvas/.context/story-map.md` | a step shows its own screen, else its scenario's, else its story's (`_screen_of` in `nodes.py`) |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario Outline: The frame shows the nearest design canvas screen for the step <!-- id:sc-0tbx3o -->

*Given* a step has ${step has} <!-- id:st-aktvpf -->  
  *And* its scenario has ${its scenario has} <!-- id:st-9kj951 -->  
  *And* its story has ${its story has} <!-- id:st-lg5nr7 -->  
*When* the explorer reaches that step <!-- id:st-3y0l6w -->  
*Then* the frame shows ${frame shows} <!-- id:st-p90zk4 -->

##### Examples

| step has | its scenario has | its story has | frame shows |
| --- | --- | --- | --- |
| its own design canvas screen | any | any | the step's design canvas screen |
| no screen | a design canvas screen | any | the scenario's design canvas screen |
| no screen | no screen | a design canvas screen | the story's design canvas screen |

## Story: Join A Step Without A Screen To The Next Step <!-- id:st-cmaj86 -->

### Evidence

| Source | Note |
|--------|------|
| `harness/design_canvas/.context/story-map.md` | `_story_entry` in `nodes.py` groups a step with no screen with the next one that has one |

#### Scenario: A step with no screen joins the next step that has one <!-- id:sc-aat9bf -->

*Given* Activate Ticket's step 2 has no design canvas screen of its own <!-- id:st-7p30qn -->  
  *And* step 3 has one <!-- id:st-qysvil -->  
*When* the explorer lists Activate Ticket's steps <!-- id:st-tzey6l -->  
*Then* steps 2 and 3 show as one entry <!-- id:st-ez53eq -->  
  *And* picking it shows step 3's design canvas screen <!-- id:st-0m4zgk -->

## Story: Show A Screenshot When No Screen Runs <!-- id:st-zc7b8d -->

### Evidence

| Source | Note |
|--------|------|
| `harness/design_canvas/.context/story-map.md` | the step's screenshot when no prototype applies, skipping blank captures (`_blank` in `nodes.py`) |

#### Scenario: The frame shows the step's screenshot <!-- id:sc-0zawaw -->

*Given* a step has a screenshot <!-- id:st-azv1tg -->  
  *But* no design canvas screen applies to it <!-- id:st-dl5947 -->  
*When* the explorer shows that step <!-- id:st-m9uj3u -->  
*Then* the frame shows the step's screenshot <!-- id:st-thdboy -->

#### Scenario: A blank capture is skipped <!-- id:sc-a5axnr -->

*Given* a step's only screenshot is a blank capture <!-- id:st-cczcmi -->  
  *But* no design canvas screen applies to it <!-- id:st-t68g7i -->  
*When* the explorer shows that step <!-- id:st-yh9ld9 -->  
*Then* the frame says there is no screen for this step yet <!-- id:st-nll0tq -->

## Story: Keep Each Screen's Own Stylesheets <!-- id:st-icq6m8 -->

### Evidence

| Source | Note |
|--------|------|
| `harness/design_canvas/.context/story-map.md` | `_stylesheets` in `nodes.py` links every stylesheet the prototype screens use |

#### Scenario: A design canvas screen keeps its look inside the explorer <!-- id:sc-4ly3ao -->

*Given* the CDD Kanban design canvas screen links its own stylesheet <!-- id:st-vyhci4 -->  
*When* the explorer draws the CDD Kanban screen <!-- id:st-hyhbcy -->  
*Then* the screen looks as it does on its own artboard <!-- id:st-emljv8 -->  
  *And* the explorer's panel styles do not reach it <!-- id:st-ide4yj -->

## Story: Open Story Explorer From Screen Frame <!-- id:st-jlqbk2 -->

### Evidence

| Source | Note |
|--------|------|
| `harness/design_canvas/.context/story-map.md` | Open The Story Explorer From A Thumbnail |
| artifact comment, 2026-11-06 | "this should be another pane that opens up; default pos is below the story map" |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario: The story explorer opens as its own view below the story map <!-- id:sc-5bb568 -->

*Given* checkout-flow's story map shows Screen frames <!-- id:st-gs1kf2 -->  
  *But* the story explorer is not open <!-- id:st-va0e27 -->  
*When* the Person explores ++Activate Ticket++ from its frame <!-- id:st-q7qpyh -->  
*Then* the story explorer opens below the story map on ++Activate Ticket++ <!-- id:st-0tobyd -->  
  *And* its frame shows the CDD Kanban artboard from the design canvas <!-- id:st-fa00h9 -->  
  *And* ++Activate Ticket++'s frame reads in explorer <!-- id:st-7ywfh4 -->

#### Scenario: Exploring another story changes the open explorer <!-- id:sc-2hba78 -->

*Given* the story explorer is open on ++Activate Ticket++ <!-- id:st-b6bo9t -->  
*When* the Person explores ++Open Ticket Session++ from its frame <!-- id:st-aqj45h -->  
*Then* the explorer moves to ++Open Ticket Session++ <!-- id:st-mzcrpu -->  
  *And* its frame shows the Ticket Details artboard from the design canvas <!-- id:st-swhllu -->
