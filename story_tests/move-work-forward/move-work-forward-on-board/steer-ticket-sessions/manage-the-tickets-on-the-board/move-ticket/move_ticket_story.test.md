---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Move Ticket

#### Scenario: Move a ticket on to the next column

*Given* the [ticket](../../../../../../space/kanban/.context/kanban-model.md#ticket--card) ready-to-move is in Discovery's Done
*When* the Person moves ready-to-move on
*Then* ready-to-move is In progress in Specification and selected
*And* its session log ends with move Specification

#### Scenario: Drag a ticket into a stage's Done whatever its work

*Given* the [ticket](../../../../../../space/kanban/.context/kanban-model.md#ticket--card) move-me is In progress in Discovery with nothing done
*When* the Person moves move-me into Implementation's Done
*Then* move-me shows in Implementation's Done and is selected

#### Scenario: Move a ticket back to the previous column

*Given* the [ticket](../../../../../../space/kanban/.context/kanban-model.md#ticket--card) second-spec is In progress in Specification
*When* the Person moves second-spec back
*Then* second-spec shows in Discovery's Done

#### Scenario: Announce a ticket that moved

*Given* the session board shows the [ticket](../../../../../../space/kanban/.context/kanban-model.md#ticket--card) move-me In progress in Discovery
*When* another chat moves move-me into Discovery's Done
*Then* a toast says Move me moved to Discovery · Done

#### Scenario: Move a ticket into the Backlog with its work

*Given* the [ticket](../../../../../../space/kanban/.context/kanban-model.md#ticket--card) back-to-backlog is In progress in Discovery with its story map generated
*When* the Person moves back-to-backlog into the Backlog
*Then* the Backlog shows the [backlog item](../../../../../../space/kanban/.context/kanban-model.md#backlogitem--card) Back to backlog and it is selected
*And* a toast says Back to backlog moved to Backlog
*But* no stage shows back-to-backlog

#### Scenario: Move a ticket into Hardening

> Walked by hand on 2026-11-24 (Flow A), on a board of the throwaway project board-sandbox served by the dev lane at f65c11a24; the screens are in [walks/hardening/](../../display-ticket-board/walks/hardening). Not yet captured in a browser story test.

> Evidence: a board served by a cdd server that has no Hardening stage, such as a stable lane older than the stage, draws no Hardening column and shows a ticket whose session log moved it into Hardening In progress in Discovery.

*Given* the session board shows the [ticket](../../../../../../space/kanban/.context/kanban-model.md#ticket--card) second-spec In progress in Specification, and almost-shipped in Hardening's Done ([screen](../../display-ticket-board/walks/hardening/1-given-board-with-hardening.png))
*When* the Person drags second-spec into Hardening's In progress
*Then* second-spec shows In progress in the Hardening [stage](../../../../../../space/kanban/.context/kanban-model.md#stage--column), between Implementation and Complete
*And* a toast says Second spec moved to Hardening · In progress ([screen](../../display-ticket-board/walks/hardening/2-when-dragged-into-hardening.png))
*And* the ticket's details read Hardening · in progress, with Stories hardening and BDD hardening under the Hardening head and no hardening [fidelity](../../../../../../space/kanban/.context/kanban-model.md#fidelityguidance) for DDD, UX, or Clean Engineering
*When* the Person presses second-spec's card
*Then* the card lists Stories hardening and BDD hardening as its work in the stage ([screen](../../display-ticket-board/walks/hardening/3-then-card-shows-hardening-fidelities.png))
*When* the Person drags second-spec into Hardening's Done
*Then* second-spec shows in Hardening's Done, below almost-shipped
*And* a toast says Second spec moved to Hardening · Done ([screen](../../display-ticket-board/walks/hardening/4-when-moved-to-hardening-done.png))
*And* the catalog's board shows a Hardening column with hardening for Stories and BDD ([screen](../../display-ticket-board/walks/hardening/5-catalog-board-hardening-column.png)), and its approach page shows Hardening between Implement and Validate ([screen](../../display-ticket-board/walks/hardening/6-catalog-approach-hardening-stage.png))

#### Scenario: Close a ticket moved on past Hardening

*Given* the [ticket](../../../../../../space/kanban/.context/kanban-model.md#ticket--card) almost-shipped is in Hardening's Done
*And* almost-shipped is not the active ticket
*When* the Person moves almost-shipped on into Complete
*Then* almost-shipped shows in Complete
*And* its folder is in .sessions/_complete/almost-shipped

#### Scenario: Reopen a ticket moved back out of Complete

*Given* the closed [ticket](../../../../../../space/kanban/.context/kanban-model.md#ticket--card) shipped-work is in Complete
*When* the Person moves shipped-work back
*Then* shipped-work shows in Hardening's Done
*And* its folder is back in .sessions/shipped-work

#### Scenario: Refuse a move into a column that is not a stage

*Given* the [ticket](../../../../../../space/kanban/.context/kanban-model.md#ticket--card) billing-report is In progress in Discovery
*And* billing-report is not the active ticket
*When* the Person tries to move billing-report into Complete
*Then* Complete does not take billing-report
*And* billing-report stays In progress in Discovery
