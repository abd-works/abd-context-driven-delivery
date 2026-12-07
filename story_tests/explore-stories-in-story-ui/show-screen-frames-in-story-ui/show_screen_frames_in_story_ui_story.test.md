---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Show Screen Frames In Story UI <!-- id:ep-2qiv67 -->

### Domain terms

- ++screen frame++ — the space under a story card on the story map that shows the story's design canvas screen.
- ++design canvas screen++ — an artboard on the Claude Design canvas that a story is shown on.

> In steps: ++example++ names a row of a table below; ${field} is a column of the scenario's Examples.

## Examples

### design canvas screens of checkout-flow's stories

| story | design canvas screen | frame shows |
| --- | --- | --- |
| ++Activate Ticket++ | CDD Kanban | ▶ CDD Kanban |
| ++Open Ticket Session++ | Ticket Details | ▶ Ticket Details |
| ++Move Ticket++ | none | no screen |

## Story: Switch Story Map To Screen Frames View <!-- id:st-wl2ndv -->

### Evidence

| Source | Note |
|--------|------|
| `harness/design_canvas/.context/story-map.md` | Show One Screen Thumbnail Under Each Story |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario: Screen frames show under every story <!-- id:sc-yg99hd -->

*Given* checkout-flow's story map is open <!-- id:st-qdw1p0 -->  
*When* the Person switches the story map to Screen frames <!-- id:st-9kt3b6 -->  
*Then* a design canvas screen frame shows under each story <!-- id:st-y9wk7e -->

#### Scenario: Switching back hides the frames <!-- id:sc-khyby6 -->

*Given* checkout-flow's story map shows Screen frames <!-- id:st-967zxd -->  
*When* the Person switches Screen frames off <!-- id:st-squxf6 -->  
*Then* the stories show without frames <!-- id:st-ktk1ks -->

## Story: Show Screen Frame Under Each Story <!-- id:st-rn452n -->

### Evidence

| Source | Note |
|--------|------|
| `harness/design_canvas/.context/story-map.md` | Show One Screen Thumbnail Under Each Story; Mark A Thumbnail With No Screenshot |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario Outline: Each story's frame names its design canvas screen <!-- id:sc-bsegzq -->

*Given* checkout-flow's story map shows Screen frames <!-- id:st-q49hoy -->  
  *And* ${story} is shown on ${design canvas screen} <!-- id:st-vxsa8a -->  
*When* the story map draws ${story} <!-- id:st-g9t13y -->  
*Then* ${story}'s frame shows ${frame shows} <!-- id:st-v33gjm -->

##### Examples

| story | design canvas screen | frame shows |
| --- | --- | --- |
| Activate Ticket | the CDD Kanban design canvas screen | ▶ CDD Kanban |
| Open Ticket Session | the Ticket Details design canvas screen | ▶ Ticket Details |
| Move Ticket | no design canvas screen | no screen |

## Story: Mark Story Without A Screen <!-- id:st-00jm65 -->

### Evidence

| Source | Note |
|--------|------|
| `harness/design_canvas/.context/story-map.md` | Mark A Thumbnail With No Screenshot |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario: A story with no design canvas screen says so <!-- id:sc-506tof -->

*Given* checkout-flow's story map shows Screen frames <!-- id:st-nawo0a -->  
  *But* ++Move Ticket++ has no design canvas screen <!-- id:st-vs5v1x -->  
*When* the story map draws ++Move Ticket++ <!-- id:st-ykybh0 -->  
*Then* ++Move Ticket++'s frame says no screen <!-- id:st-qrki2m -->  
  *And* exploring ++Move Ticket++ is disabled <!-- id:st-4of237 -->
