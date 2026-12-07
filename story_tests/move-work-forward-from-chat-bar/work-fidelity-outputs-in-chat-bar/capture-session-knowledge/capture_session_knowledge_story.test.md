---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Capture Session Knowledge <!-- id:ep-303uje -->

### Domain terms

- ++handoff++ — a note in the session folder saying what was done and what to do next, so the next session never starts cold.
- ++correction++ — a mistake in work Claude just generated and the fix for it, logged in `corrections.log` beside that work.
- ++decision record++ — a CDR in the module's `cdr/` folder saying what was decided and why.
- ++offer++ — a card in the chat panel with its buttons; the Person accepts or skips it.

> In steps: ++example++ names a row of a table below; ${field} is a column of the scenario's Examples.

## Examples

### offers

| offer | card text | buttons | accepted result |
| --- | --- | --- | --- |
| ++handoff written++ | Session ending · handoff written to .sessions/checkout-flow/handoff-20261106T2340.md | Open handoff | the handoff opens in the Inspector |
| ++correction++ | Add the mistake and the correction to harness/.context/corrections.log? | Add entry, Skip | an entry is added to corrections.log |
| ++decision++ | Record it as a decision in harness/.context/cdr/? | Record decision, Skip | a decision record is written in cdr/ |

## Story: Write Handoff When Session Ends <!-- id:st-329ts6 -->

### Evidence

| Source | Note |
|--------|------|
| `.sessions/_backlog/suggest-the-next-step.md` | "Automatic handoff" |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario: A handoff is written when the Person closes the session <!-- id:sc-1ou2xx -->

*Given* checkout-flow is the active ticket <!-- id:st-d4t9fk -->  
  *And* work has been done in its session <!-- id:st-3jciab -->  
*When* the Person closes the session <!-- id:st-tr1c7i -->  
*Then* the chat panel says a handoff was written into checkout-flow's session folder <!-- id:st-p03scn -->  
  *And* it offers Open handoff <!-- id:st-f4dyms -->

#### Scenario: Opening the written handoff shows it in the Inspector <!-- id:sc-fbv60q -->

*Given* the chat panel offers the ++handoff written++ card <!-- id:st-ksgb2o -->  
*When* the Person opens the handoff <!-- id:st-qv4y3s -->  
*Then* the handoff opens in the Inspector <!-- id:st-zdgll5 -->  
  *And* the card leaves the chat panel <!-- id:st-0rmkz1 -->

## Story: Offer Correction Log Entry <!-- id:st-oex5bu -->

### Evidence

| Source | Note |
|--------|------|
| `.sessions/_backlog/suggest-the-next-step.md` | "Correction capture" |
| `.claude/rules/learning-from-corrections.md` | log only a miss in work just generated, in `corrections.log` beside that work |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario: Rejecting generated work offers a correction entry <!-- id:sc-u6a61n -->

*Given* Claude has just generated checkout-flow's story map <!-- id:st-zh59q1 -->  
*When* the Person rejects the generated story map <!-- id:st-xqan2d -->  
*Then* the chat panel offers to add the mistake to harness/.context/corrections.log <!-- id:st-zkbykf -->  
  *And* it offers Add entry and Skip <!-- id:st-upd2so -->

#### Scenario: Changing work Claude did not just generate offers no correction <!-- id:sc-lyvf0z -->

*Given* checkout-flow's story map was generated in an earlier session <!-- id:st-tw2a2a -->  
*When* the Person asks for a story to be renamed <!-- id:st-lyy7yi -->  
*Then* the chat panel offers no correction entry <!-- id:st-nlo431 -->

#### Scenario Outline: The Person answers the correction offer <!-- id:sc-hjd2h7 -->

*Given* the chat panel offers the ++correction++ card <!-- id:st-xbzkzn -->  
*When* the Person chooses ${answer} <!-- id:st-0u48l1 -->  
*Then* ${result} <!-- id:st-up5ucg -->  
  *And* the card leaves the chat panel <!-- id:st-f1wmox -->

##### Examples

| answer | result |
| --- | --- |
| Add entry | an entry naming the mistake and the correction is added to corrections.log |
| Skip | corrections.log is unchanged |

## Story: Offer Decision Record <!-- id:st-fd7z70 -->

### Evidence

| Source | Note |
|--------|------|
| `.sessions/_backlog/suggest-the-next-step.md` | "Correction capture": the same check spots a decision |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario: Settling a question offers a decision record <!-- id:sc-jqvtnm -->

*Given* a design question is open in checkout-flow's chat <!-- id:st-22rzf3 -->  
*When* the Person settles the question <!-- id:st-aq2por -->  
*Then* the chat panel offers to record the decision in harness/.context/cdr/ <!-- id:st-5adj79 -->  
  *And* it offers Record decision and Skip <!-- id:st-en34la -->

#### Scenario: Recording the decision writes a CDR <!-- id:sc-ngdzr5 -->

*Given* the chat panel offers the ++decision++ card <!-- id:st-du5mtl -->  
*When* the Person records the decision <!-- id:st-o1x794 -->  
*Then* a decision record is written in harness/.context/cdr/ naming what was decided and why <!-- id:st-8xgbfg -->  
  *And* the card leaves the chat panel <!-- id:st-ee6jrv -->
