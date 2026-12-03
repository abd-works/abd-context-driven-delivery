---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Arrange Board And Ticket Details <!-- id:ep-wv936f -->

## Story: Arrange Board And Details <!-- id:st-2st2ef -->

#### Scenario: Give the board more height <!-- id:sc-4fpd7p -->

*Given* the page is 900 pixels high <!-- id:st-x0sczr -->
*When* the Person resizes the board to 300 pixels <!-- id:st-md9kng -->
*Then* the [board](../../../../space/kanban/.context/kanban-model.md#board) region is 300 pixels high and the details take the rest <!-- id:st-1u6a9c -->

#### Scenario: Keep both regions open <!-- id:sc-70hhme -->

*Given* the page is 900 pixels high <!-- id:st-nycxfb -->
*When* the Person resizes the board to 10 pixels <!-- id:st-c7lsdj -->
*Then* the [board](../../../../space/kanban/.context/kanban-model.md#board) region stays 160 pixels high <!-- id:st-7khakn -->
*When* the Person resizes the board to 5000 pixels <!-- id:st-4ars2g -->
*Then* the board region stops at 650 pixels, so the details stay open <!-- id:st-whpn7x -->

#### Scenario: Open with the board over the whole page <!-- id:sc-33a5u3 -->

*When* the Person opens the session board <!-- id:st-x9d8nd -->
*Then* the [board](../../../../space/kanban/.context/kanban-model.md#board) takes the whole page <!-- id:st-g9sw18 -->
*And* the details are collapsed until the Person collapses the board <!-- id:st-ts1pxs -->

#### Scenario: Expand one region and show both again <!-- id:sc-h00wlj -->

*Given* the board and the details share the page <!-- id:st-n375tp -->
*When* the Person expands the board <!-- id:st-srvqsr -->
*Then* the [board](../../../../space/kanban/.context/kanban-model.md#board) takes the whole page <!-- id:st-psop5e -->
*When* the Person collapses the board <!-- id:st-shcyjf -->
*Then* the board and the details share the page again <!-- id:st-1ulcyd -->

## Story: Display Ticket Details <!-- id:st-y0wg8c -->

#### Scenario: Show the ticket of a card pressed anywhere <!-- id:sc-p3a9h0 -->

*Given* the [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) billing-report is In progress in Discovery with nothing recorded <!-- id:st-uwwd8v -->
*When* the Person selects billing-report's card <!-- id:st-jo44ad -->
*Then* the details show Billing report, root whole repository, and Discovery · in progress <!-- id:st-68del0 -->
*And* the details say No handoff yet and Next: stories-story-map, generate <!-- id:st-vd5m5z -->
*And* the details show a tile for each enabled [fidelity](../../../../space/kanban/.context/kanban-model.md#fidelityguidance) with its [fidelity progress](../../../../space/kanban/.context/kanban-model.md#fidelityprogress) <!-- id:st-2zuf01 -->

#### Scenario: Show the active ticket with no card pressed <!-- id:sc-9563p0 -->

*Given* checkout-flow is the active [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) <!-- id:st-7ut2as -->
*But* no card is pressed <!-- id:st-7aijv0 -->
*When* the session board draws the details <!-- id:st-litbse -->
*Then* the details show Checkout flow <!-- id:st-3lyjqk -->

#### Scenario: Show main when no other ticket is opened <!-- id:sc-vnfmbe -->

*Given* no [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) is opened, so main, the default session, is the active ticket <!-- id:st-0kifje -->
*But* no card is pressed <!-- id:st-c1wov6 -->
*When* the session board draws the details <!-- id:st-0x32k5 -->
*Then* the details show main <!-- id:st-5hno7s -->

#### Scenario: Name a split ticket by the ticket it came from <!-- id:sc-d5k6hy -->

*Given* the [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) child has scope story and parent epic in its session.json <!-- id:st-9bcq6k -->
*When* the Person selects child's card <!-- id:st-isdcax -->
*Then* the details read child · story of epic <!-- id:st-aem15z -->

#### Scenario: Say another session must be activated to act on a locked ticket <!-- id:sc-v5wfiu -->

*Given* Active session only is on <!-- id:st-ghms3r -->
*And* checkout-flow is the active [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) <!-- id:st-ig5or4 -->
*When* the Person selects billing-report's card <!-- id:st-8dmjsz -->
*Then* the details say Activate this session to run actions <!-- id:st-nu1tke -->

#### Scenario: Name the board's own project <!-- id:sc-3vi5zd -->

*Given* the session board runs in board-sandbox <!-- id:st-27nery -->
*When* the details show a ticket <!-- id:st-og5nu4 -->
*Then* their corner names board-sandbox <!-- id:st-yw6qxw -->

## Story: Set Stage WIP Limit <!-- id:st-0sbk95 -->

#### Scenario: Set a stage's limit <!-- id:sc-gkan9w -->

*Given* the Discovery [stage](../../../../space/kanban/.context/kanban-model.md#stage--column) has the limit 3 <!-- id:st-nl8ihg -->
*When* the Person sets Discovery's limit to 4 <!-- id:st-4dmmgi -->
*Then* Discovery shows the limit 4 <!-- id:st-givpyi -->
*And* the limit is still 4 when the board is read again <!-- id:st-byilg0 -->

#### Scenario: Give every stage a limit of 3 until a person sets one <!-- id:sc-ayotjs -->

*Given* the [repository](../../../../space/kanban/.context/kanban-model.md#repo) has no .sessions/_board.json <!-- id:st-ql6xfb -->
*When* the session board reads the [board](../../../../space/kanban/.context/kanban-model.md#board) <!-- id:st-2mz623 -->
*Then* Discovery, Specification, and Implementation each show the limit 3 <!-- id:st-fs5uxk -->

#### Scenario: Show a stage over its limit <!-- id:sc-lfatzj -->

*Given* the Discovery [stage](../../../../space/kanban/.context/kanban-model.md#stage--column) holds the [tickets](../../../../space/kanban/.context/kanban-model.md#ticket--card) billing-report, move-me, and back-to-backlog <!-- id:st-5th4v1 -->
*When* the Person sets Discovery's limit to 2 <!-- id:st-wwjb6k -->
*Then* Discovery's count shows in red, over its limit <!-- id:st-7n6a17 -->

#### Scenario: Change nothing for a limit that is not a whole number <!-- id:sc-qz1phd -->

*Given* the Discovery [stage](../../../../space/kanban/.context/kanban-model.md#stage--column) has the limit 3 <!-- id:st-e2mvy6 -->
*When* the Person types many as Discovery's limit <!-- id:st-tpy0us -->
*Then* Discovery still shows the limit 3 <!-- id:st-cv2t92 -->
*But* no limit is saved <!-- id:st-zci1o1 -->

## Story: Arrange Side Panel <!-- id:st-7qq5z5 -->

#### Scenario: Set a panel's width <!-- id:sc-s1reap -->

*Given* the help panel is open beside the board <!-- id:st-gz5nxr -->
*When* the Person widens the help panel to 700 pixels <!-- id:st-5tlkrw -->
*Then* the help panel is 700 pixels wide <!-- id:st-z6qupy -->
*When* the Person narrows the help panel to 10 pixels <!-- id:st-nemiex -->
*Then* the help panel stops at 360 pixels <!-- id:st-r3cnf0 -->

#### Scenario: Expand one panel at a time <!-- id:sc-ps8025 -->

*Given* the report panel and the help panel are open <!-- id:st-taqd9q -->
*And* the report panel is expanded <!-- id:st-6485j5 -->
*When* the Person expands the help panel <!-- id:st-g9jmn8 -->
*Then* the help panel takes the board's width less the other open panels <!-- id:st-2ujj7p -->
*And* the report panel is no longer expanded <!-- id:st-j6qi59 -->

#### Scenario: Close a side panel <!-- id:sc-pbkhpi -->

*Given* checkout-flow's validation report panel is open <!-- id:st-036cnq -->
*When* the Person closes the report panel <!-- id:st-j3yut2 -->
*Then* no side panel is open <!-- id:st-evncxn -->

#### Scenario: Keep the columns' width when a panel opens <!-- id:sc-7ldn9n -->

*Given* the [board](../../../../space/kanban/.context/kanban-model.md#board) shows its five [columns](../../../../space/kanban/.context/kanban-model.md#column) at their own width <!-- id:st-in5l1t -->
*When* the Person opens checkout-flow's validation report <!-- id:st-vimbea -->
*Then* the columns keep their width and scroll sideways beside the report panel <!-- id:st-ouea0z -->

## Story: Expand Ticket From Empty Area <!-- id:st-f19mul -->

### Evidence

| Source | Note |
|--------|------|
| `.sessions/_backlog/maintain-tickets-on-board.md` | "click any empty area to expand ticket" |
| `space/kanban/app/src/kanban/ticket/ticket-card-view.tsx:57`, `:198` | Observed: a press on a card chooses it and shows its details; only the expand mark opens its actions |

#### Scenario: Expand a card from an empty area <!-- id:sc-9j9br9 -->

*Given* the [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) checkout-flow's card is collapsed on the [board](../../../../space/kanban/.context/kanban-model.md#board) <!-- id:st-3hvu5f -->
*When* the Person presses an empty area of checkout-flow's card <!-- id:st-knuaj5 -->
*Then* checkout-flow's card is expanded to show its actions <!-- id:st-p8l62n -->
*And* the details show checkout-flow <!-- id:st-hqcd1e -->

#### Scenario: Leave a card's controls to do their own work <!-- id:sc-f7nc43 -->

*Given* the [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) checkout-flow's card is collapsed on the [board](../../../../space/kanban/.context/kanban-model.md#board) <!-- id:st-hfr14y -->
*When* the Person opens checkout-flow's files from its card <!-- id:st-l3trw2 -->
*Then* checkout-flow's files show <!-- id:st-2qkhqz -->
*And* checkout-flow's card stays collapsed <!-- id:st-anh4kr -->

#### Scenario: Expand one ticket's card at a time <!-- id:sc-slsaat -->

*Given* the card of the [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) checkout-flow is expanded over the board <!-- id:st-b8i1vf -->
*When* the Person expands billing-report's card <!-- id:st-mgp35o -->
*Then* billing-report's card is expanded with a tile for each enabled Discovery fidelity <!-- id:st-fwigka -->
*And* checkout-flow's card is closed <!-- id:st-3lo6k7 -->

#### Scenario: Open a card on the fidelity of a pressed segment <!-- id:sc-jc52kg -->

*Given* billing-report's card shows a segment for the story_map [fidelity](../../../../space/kanban/.context/kanban-model.md#fidelityguidance) <!-- id:st-e13iy5 -->
*When* the Person opens billing-report's story_map segment <!-- id:st-d7k7hw -->
*Then* billing-report's card is expanded with the story_map tile's action bar open <!-- id:st-42k6tr -->
