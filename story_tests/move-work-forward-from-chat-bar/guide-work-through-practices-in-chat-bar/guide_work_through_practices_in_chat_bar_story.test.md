---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Guide Work Through Practices In Chat Bar <!-- id:ep-9y762x -->

### Domain terms

- ++files pane++ — the pane the chat bar opens beside the chat, as the CDD Kanban opens its files panel, holding a fidelity's files or its validation report.
- ++action button++ — the band's ▶ chip and its ▾ action list, which run an action on the fidelity the band shows.

## Story: Read Validation Report From Chat Bar <!-- id:st-n3efsu -->

### Evidence

| Source | Note |
|--------|------|
| `.sessions/chat-ui-defects/chat-ui-defects.md` | Observed 2026-11-07: opening stories-scenarios-20261107T001054.md showed it inside the chat interface; it opens in the side panel |

#### Scenario: Read the violations from their count <!-- id:sc-ybmaiy -->

*Given* checkout-flow's clean-engineering-model has 7 violations in its latest validation report <!-- id:st-hhgo0e -->  
*When* the Person presses the count 7 <!-- id:st-rtb8gw -->  
*Then* the report opens in its own tab of the side panel <!-- id:st-yyhwjh -->  
  *And* its text is drawn as markdown there, not in the chat <!-- id:st-qjez76 -->

## Story: Invoke Next Fidelity Action <!-- id:st-vmh98o -->

### Evidence

| Source | Note |
|--------|------|
| `.sessions/chat-ui-defects/chat-ui-defects.md` | Observed 2026-11-07: every action the chat bar sends must include the session param and the format param; with the story map picked, ▶ and its ▾ action list left the band |
| `harness/guidance_actions/guidance_actions.py` | every guidance action reads a `format=` word and a `session=` word from its guidance |

#### Scenario: Run the next action on the selected fidelity <!-- id:sc-04gxjg -->

*Given* checkout-flow's ux-mockup is generated and is the selected fidelity <!-- id:st-ennrof -->  
*When* the Person runs the next action <!-- id:st-x9391g -->  
*Then* /actions-validate ux-mockup in markdown, in checkout-flow's session, waits in the prompt box for the Person to send <!-- id:st-9t3w5p -->

#### Scenario: Keep the action button on a done fidelity <!-- id:sc-64fl98 -->

*Given* checkout-flow's stories-scenarios is done and is the selected fidelity <!-- id:st-1k9u3n -->  
*When* the Chat Bar draws checkout-flow <!-- id:st-40icwp -->  
*Then* the button still shows, offering the stage's first action, generate stories-scenarios <!-- id:st-qtu7y6 -->  
  *And* its ▾ still opens the action list <!-- id:st-fmve42 -->

## Story: Read Validation Report From Chat Bar (round 2) <!-- id:st-66yn1u -->

### Evidence

| Source | Note |
|--------|------|
| `.sessions/chat-ui-defects/e2e/e2e-report.md` §4 | the chat bar's report tab showed no out-of-date notice; "Open in draw.io" submitted a prompt to the chat as the user |

#### Scenario: Say a report's saved graph is out of date in its tab <!-- id:sc-p299wu -->

*Given* checkout-flow's clean-engineering-model has 7 violations in a report whose saved graph is out of date <!-- id:st-d1hb8q -->  
*When* the Person presses the count 7 <!-- id:st-vnkwy9 -->  
*Then* the report's tab says its saved graph is out of date <!-- id:st-y7ng5l -->  
  *And* Validate again puts clean-engineering-model's validate command in the prompt <!-- id:st-edyj9f -->

#### Scenario: Open a diagram in the draw.io editor <!-- id:sc-nc2zux -->

Moved (2026-11-14) to the Files app's scenarios, Open Diagram In Files App.
