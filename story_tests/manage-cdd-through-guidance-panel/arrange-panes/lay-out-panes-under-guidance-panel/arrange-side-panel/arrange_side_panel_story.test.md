---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Arrange Side Panel

#### Scenario: Set a panel's width

*Given* the help panel is open beside the board
*When* the Person widens the help panel to 700 pixels
*Then* the help panel is 700 pixels wide
*When* the Person narrows the help panel to 10 pixels
*Then* the help panel stops at 360 pixels

#### Scenario: Expand one panel at a time

*Given* the report panel and the help panel are open
*And* the report panel is expanded
*When* the Person expands the help panel
*Then* the help panel takes the board's width less the other open panels
*And* the report panel is no longer expanded

#### Scenario: Close a side panel

*Given* checkout-flow's validation report panel is open
*When* the Person closes the report panel
*Then* no side panel is open

#### Scenario: Keep the columns' width when a panel opens

*Given* the [board](../../../../../space/kanban/.context/kanban-model.md#board) shows its five [columns](../../../../../space/kanban/.context/kanban-model.md#column) at their own width
*When* the Person opens checkout-flow's validation report
*Then* the columns keep their width and scroll sideways beside the report panel
