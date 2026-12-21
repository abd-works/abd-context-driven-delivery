---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Display Fidelity Chips for Selected Stages

### Evidence

| Source | Note |
|--------|------|
| `harness/chat-ui/pane/hooks/chat-bar/chat-bar-view.tsx` `PracticeDotView`, `fidelity-progress-client.ts` `PracticeDotClient` | observed in the code, 2026-11-23: one dot per practice, not per fidelity |

#### Scenario: Show one dot for each practice of the shown stage

*Given* checkout-flow is the active [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card), in Discovery, with Stories and DDD turned on for its session
  *And* its story-map is validated while its bounded-context is not generated
*When* the Chat Bar draws the practice dots
*Then* a Stories square shows in Stories' colour, shaded as validated
  *And* a DDD square shows in DDD's colour, shaded as not generated
  *And* hovering the Stories square shows story-map above it

#### Scenario: Show a practice's violations beside its dot

*Given* checkout-flow's story-map has 3 violations from its last validate
*When* the Chat Bar draws the practice dots
*Then* 3 shows in red beside the Stories square
*When* the Person opens the violations of the Stories practice
*Then* story-map's validation report opens

#### Scenario: Draw a practice turned off faint, with no violations

*Given* checkout-flow's session has UX turned off
  *And* its ia has 2 violations
*When* the Chat Bar draws the practice dots
*Then* the UX square is faint
  *And* no violation count shows beside it

#### Scenario: Turn a practice on or off for the session

*Given* checkout-flow's session has DDD turned on
*When* the Person turns DDD off from its dot
*Then* checkout-flow's session holds DDD turned off
  *And* the DDD square is faint

#### Scenario: Say why a practice was not turned on or off

*Given* the cdd server refuses to change checkout-flow's guidance selection
*When* the Person turns DDD off from its dot
*Then* the failure line says "The ddd practice was not changed" with the server's reason and a Fix button
