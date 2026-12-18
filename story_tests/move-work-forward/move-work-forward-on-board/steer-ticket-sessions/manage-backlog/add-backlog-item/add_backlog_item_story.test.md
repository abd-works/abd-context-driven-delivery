---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Add Backlog Item

#### Scenario: Add an idea to the Backlog

*Given* the Backlog [column](../../../../../../space/kanban/.context/kanban-model.md#column) has no [backlog item](../../../../../../space/kanban/.context/kanban-model.md#backlogitem--card) titled Gift cards
*When* the Person adds the backlog item Gift cards with the text Sell gift cards.
*Then* the Backlog shows Gift cards with the text Sell gift cards.
*And* Gift cards is selected and the form is closed
*And* a toast says Gift cards added to Backlog

#### Scenario: Keep Add off with no title

*Given* the new backlog item form is open
*But* the Person has typed no title
*When* the Person tries to add the item
*Then* Add stays off
*And* no [backlog item](../../../../../../space/kanban/.context/kanban-model.md#backlogitem--card) is written

#### Scenario: Refuse an idea whose title another idea's file has

> Test: maintain-tickets.story.shared.py, replayed by the domain spec.

> Evidence: exploratory-testing defect gizmo-13. space/kanban module-context: a backlog item's file is the only copy of the idea.

*Given* the Backlog keeps the idea Gift cards, with the text Sell gift cards.
*When* the Person adds an idea titled Gift cards with another text
*Then* the board says the Backlog already keeps an idea in .sessions/_backlog/gift-cards.md
*And* that file still says Sell gift cards.

#### Scenario: Refuse an idea whose title gives its file no name

> Test: maintain-tickets.story.shared.py, replayed by the domain spec.

> Evidence: exploratory-testing defect gizmo-13.

*Given* the [board](../../../../../../space/kanban/.context/kanban-model.md#board) shows the Backlog
*When* the Person adds an idea whose title is empty, or 日本語
*Then* the board says the title gives no name
*And* no file named .md is written in the Backlog
