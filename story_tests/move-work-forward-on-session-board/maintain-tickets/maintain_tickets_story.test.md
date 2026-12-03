---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Maintain Tickets <!-- id:ep-itrdz4 -->

### Domain terms

- ++ticket text++ — what a ticket is about, kept in the markdown file in its session folder (checkout-flow.md), or in a backlog item's file.
- ++tag++ — a word a person puts on a ticket's session; its card shows it.

## Examples

Seed state from `space/kanban/session_board_examples.py`, which the shared stories and the screen specs seed from.

### ticket

| ticket | title | text | tags |
| --- | --- | --- | --- |
| ++checkout-flow++ | Checkout flow | Pay for the basket. |  |
| ++pet-visits++ | Pet visits | Book a visit for a pet. |  |
| ++confirm-order++ | Confirm order | Show the order and take the payment. |  |
| ++sign-up++ | Sign up |  |  |
| ++no-such-ticket++ | (no session folder) |  |  |

### backlog item

| backlog item | text |
| --- | --- |
| ++Gift cards++ | Sell gift cards. |
| ++Returns and refunds++ | Refund an order. |

### tag

| tag |
| --- |
| ++billing++ |
| ++urgent++ |

## Story: Add Backlog Item <!-- id:st-zop5l9 -->

#### Scenario: Add an idea to the Backlog <!-- id:sc-wsbhep -->

*Given* the Backlog [column](../../../space/kanban/.context/kanban-model.md#column) has no [backlog item](../../../space/kanban/.context/kanban-model.md#backlogitem--card) titled Gift cards <!-- id:st-kwlmq6 -->
*When* the Person adds the backlog item Gift cards with the text Sell gift cards. <!-- id:st-bgcwhf -->
*Then* the Backlog shows Gift cards with the text Sell gift cards. <!-- id:st-2ao6az -->
*And* Gift cards is selected and the form is closed <!-- id:st-pdqou0 -->
*And* a toast says Gift cards added to Backlog <!-- id:st-6agadj -->

#### Scenario: Keep Add off with no title <!-- id:sc-k94zfb -->

*Given* the new backlog item form is open <!-- id:st-ow7dt8 -->
*But* the Person has typed no title <!-- id:st-y8vo4i -->
*When* the Person tries to add the item <!-- id:st-9gg37e -->
*Then* Add stays off <!-- id:st-x23hdq -->
*And* no [backlog item](../../../space/kanban/.context/kanban-model.md#backlogitem--card) is written <!-- id:st-b9o0xu -->

#### Scenario: Refuse an idea whose title another idea's file has <!-- id:sc-4noll2 -->

> Test: maintain-tickets.story.shared.py, replayed by the domain spec.

> Evidence: exploratory-testing defect gizmo-13. space/kanban module-context: a backlog item's file is the only copy of the idea.

*Given* the Backlog keeps the idea Gift cards, with the text Sell gift cards. <!-- id:st-an28qp -->
*When* the Person adds an idea titled Gift cards with another text <!-- id:st-6r9bkd -->
*Then* the board says the Backlog already keeps an idea in .sessions/_backlog/gift-cards.md <!-- id:st-s2kdl2 -->
*And* that file still says Sell gift cards. <!-- id:st-x5glm3 -->

#### Scenario: Refuse an idea whose title gives its file no name <!-- id:sc-1x1w10 -->

> Test: maintain-tickets.story.shared.py, replayed by the domain spec.

> Evidence: exploratory-testing defect gizmo-13.

*Given* the [board](../../../space/kanban/.context/kanban-model.md#board) shows the Backlog <!-- id:st-zxo23l -->
*When* the Person adds an idea whose title is empty, or 日本語 <!-- id:st-c9ofn7 -->
*Then* the board says the title gives no name <!-- id:st-5tfs79 -->
*And* no file named .md is written in the Backlog <!-- id:st-1dn8e6 -->

## Story: Start Backlog Item <!-- id:st-0wl58d -->

#### Scenario: Start a backlog item in a chosen folder <!-- id:sc-epon4m -->

*Given* the [backlog item](../../../space/kanban/.context/kanban-model.md#backlogitem--card) Gift cards is in the Backlog <!-- id:st-z8y6r2 -->
*And* the [repository](../../../space/kanban/.context/kanban-model.md#repo) has the folders src/billing and src/visits <!-- id:st-hwsjlo -->
*When* the Person starts Gift cards <!-- id:st-ojqigj -->
*Then* the roots dialog lists the top folders of the repository <!-- id:st-32o5fx -->
*And* Gift cards is still in the Backlog <!-- id:st-634bz7 -->
*When* the Person chooses src/visits as its root <!-- id:st-kgy4x4 -->
*Then* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) gift-cards is In progress in Discovery with root src/visits <!-- id:st-kl32st -->
*And* the roots dialog stays open on gift-cards so its practices' roots can be set <!-- id:st-fw354v -->
*And* a toast says Gift cards started in Discovery <!-- id:st-dz32kf -->

#### Scenario: Keep the idea file with the new ticket <!-- id:sc-odj4p6 -->

*Given* the [backlog item](../../../space/kanban/.context/kanban-model.md#backlogitem--card) Returns and refunds is the file .sessions/_backlog/returns-and-refunds.md <!-- id:st-fiev3s -->
*When* the Person starts Returns and refunds on the whole repository <!-- id:st-o8e4x0 -->
*Then* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) returns-and-refunds is In progress in Discovery <!-- id:st-xddq64 -->
*And* its session folder holds returns-and-refunds.md, text and all <!-- id:st-k54ftq -->
*And* its session log names the item's file <!-- id:st-ow8i25 -->
*But* the Backlog no longer shows Returns and refunds <!-- id:st-dir3at -->

#### Scenario: Bring a ticket back from the Backlog with its work <!-- id:sc-tr34n3 -->

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) sign-up was moved back out of Discovery and waits in the Backlog as the [backlog item](../../../space/kanban/.context/kanban-model.md#backlogitem--card) Sign up <!-- id:st-52hshm -->
*And* its folder .sessions/_backlog/sign-up/ keeps its session log <!-- id:st-zpq6tp -->
*When* the Person starts Sign up <!-- id:st-j5mfpf -->
*Then* sign-up is back on the board with its session log and session.json <!-- id:st-dwkg23 -->
*But* no new ticket is opened <!-- id:st-fjam8f -->

#### Scenario: Refuse to start an idea whose name a ticket already has <!-- id:sc-b13f7b -->

> Test: maintain-tickets.story.shared.py, replayed by the domain spec.

> Evidence: exploratory-testing defect gizmo-13.

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) pet-visits is on the board <!-- id:st-epycmn -->
*And* the Backlog keeps an idea titled Pet visits <!-- id:st-wrohfq -->
*When* the Person starts that idea <!-- id:st-x61rmb -->
*Then* the board says a ticket named pet-visits already exists <!-- id:st-1dajxq -->
*And* the idea stays in the Backlog <!-- id:st-75cz1i -->

## Story: Edit Ticket Text <!-- id:st-oxxuwr -->

### Evidence

| Source | Note |
|--------|------|
| `.sessions/session-board/ticket-enhancements.md` (commit b08bfe47e) | "Edit a ticket's text"; backlog item text and session ticket text, kept in a markdown file the session's instructions refer to |
| `harness/.context/ux/ticket-ui.drawio` | "edit text in markdown file" |
| `space/kanban/backlog_item.py:121-128`, `space/kanban/app/src/kanban/backlog-item/backlog-item-view.tsx:62` | Observed: starting a backlog item moves its file, text and all, into the ticket's session folder; a backlog card shows its file's text |

Intended, not built: a ticket's card does not show its text, no card edits text, and `Ticket.agent_context` does not name the file.
The realizations name the operations these scenarios need; none of them exists yet, so each is Intended. Naming the file in the agent's system prompt is a scenario of Add Active Ticket To System Prompt, the story that composes that prompt.

#### Scenario: Show a ticket's text from its session file <!-- id:sc-10oq1k -->

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) checkout-flow's [session](../../../space/kanban/.context/kanban-model.md#session) folder holds checkout-flow.md with the text Pay for the basket. <!-- id:st-wlidf7 -->
*When* the Person opens the [board](../../../space/kanban/.context/kanban-model.md#board) <!-- id:st-77dh91 -->

```realization
Board.show()
  -> checkout-flow.text
     -> self.session.text
  <- checkout-flow with the text Pay for the basket.
```

*Then* checkout-flow's card shows Pay for the basket. <!-- id:st-ppgu93 -->

#### Scenario: Edit a ticket's text <!-- id:sc-cg440h -->

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) checkout-flow's card shows Pay for the basket. <!-- id:st-12u5ot -->
*When* the Person edits checkout-flow's text to Pay for the basket by card. <!-- id:st-0pd1ql -->

```realization
CardPlacement.ticket("checkout-flow")
  <- checkout-flow
checkout-flow.edit_text("Pay for the basket by card.")
  -> self.session.keep_text("Pay for the basket by card.")
  <- checkout-flow with the text Pay for the basket by card.
```

*Then* checkout-flow.md in checkout-flow's [session](../../../space/kanban/.context/kanban-model.md#session) folder holds Pay for the basket by card. <!-- id:st-6c25kw -->
*And* checkout-flow's card shows Pay for the basket by card. <!-- id:st-hghnh6 -->

#### Scenario: Write the text file for a ticket that has none <!-- id:sc-9a0arx -->

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) pet-visits is on the [board](../../../space/kanban/.context/kanban-model.md#board) <!-- id:st-qp3zqb -->
*But* pet-visits' [session](../../../space/kanban/.context/kanban-model.md#session) folder holds no pet-visits.md <!-- id:st-3rrdh4 -->
*When* the Person edits pet-visits' text to Book a visit for a pet. <!-- id:st-3dfx62 -->

```realization
CardPlacement.ticket("pet-visits")
  <- pet-visits
pet-visits.edit_text("Book a visit for a pet.")
  -> self.session.keep_text("Book a visit for a pet.")
  <- pet-visits with the text Book a visit for a pet.
```

*Then* pet-visits.md in pet-visits' session folder holds Book a visit for a pet. <!-- id:st-rz1sth -->
*And* pet-visits' card shows Book a visit for a pet. <!-- id:st-y78d55 -->

#### Scenario: Edit a backlog item's text <!-- id:sc-octswq -->

*Given* the [backlog item](../../../space/kanban/.context/kanban-model.md#backlogitem--card) Gift cards has the text Sell gift cards. <!-- id:st-bkv458 -->
*When* the Person edits Gift cards' text to Sell gift cards at the till. <!-- id:st-1yar6v -->

```realization
BoardReads.backlog_item_called("Gift cards")
  <- Gift cards
Gift cards.edit_text("Sell gift cards at the till.")
  <- Gift cards with the text Sell gift cards at the till.
```

*Then* Gift cards' file, .sessions/_backlog/gift-cards.md, holds Sell gift cards at the till. <!-- id:st-lw2bq1 -->
*And* the Backlog shows Gift cards with the text Sell gift cards at the till. <!-- id:st-c0y3es -->

#### Scenario: Open a backlog item's text in the Files app <!-- id:sc-mcx52b -->

> Test: browser: maintain-tickets.story.ui.spec.ts. The Files app reads every file through a session; a backlog item has none, so its file opens through main's, the board's default session, as a ticket's file opens through its own.

> Evidence: requested 2026-11-23: a backlog item's text is shown in the Files app, as an in-progress ticket's is. Observed before it: the link under a backlog item's text opened the file in the app the computer opens markdown files with (`BacklogItem.open_file`).

*Given* the [backlog item](../../../space/kanban/.context/kanban-model.md#backlogitem--card) Gift cards has the text Sell gift cards. <!-- id:st-xufjes -->
*When* the Person opens Gift cards' file from its card <!-- id:st-dw97o6 -->

```realization
EditorAppClient.openFilesOn(main, { folder: 'session', file: '.sessions/_backlog/gift-cards.md' })
  -> App.open("Files")
  <- the Files app, opened on .sessions/_backlog/gift-cards.md
```

*Then* the Files app opens .sessions/_backlog/gift-cards.md <!-- id:st-22584l -->

#### Scenario: Edit a child's text inside its parent <!-- id:sc-cm4g46 -->

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) checkout-flow holds its child ticket confirm-order <!-- id:st-tc19dz -->
*And* confirm-order's text is Show the order and take the payment. <!-- id:st-rqrriy -->
*When* the Person edits confirm-order's text inside checkout-flow's card to Show the order, then take the payment. <!-- id:st-bwzo9e -->

```realization
CardPlacement.ticket("confirm-order")
  <- confirm-order
confirm-order.edit_text("Show the order, then take the payment.")
  -> self.session.keep_text("Show the order, then take the payment.")
  <- confirm-order with the text Show the order, then take the payment.
```

*Then* confirm-order.md in confirm-order's [session](../../../space/kanban/.context/kanban-model.md#session) folder holds Show the order, then take the payment. <!-- id:st-61ptpd -->
*And* opening confirm-order from checkout-flow's card shows Show the order, then take the payment. <!-- id:st-sqyu3i -->

## Story: Reorder Tickets In Column <!-- id:st-2buejm -->

### Evidence

| Source | Note |
|--------|------|
| `.sessions/session-board/ticket-enhancements.md` (commit b08bfe47e) | "Reorder tickets in a column" |
| `space/kanban/board.py:328` | Observed: the Backlog lists its items by file name; no column keeps a place a person chose |

The realizations name the operations these scenarios need; none of them exists yet, so each is Intended.

#### Scenario: Keep a ticket where it was moved in its column <!-- id:sc-n9vyo3 -->

*Given* the Discovery [column](../../../space/kanban/.context/kanban-model.md#column) shows the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) pet-visits above sign-up <!-- id:st-d9tkgi -->
*When* the Person moves sign-up above pet-visits in Discovery <!-- id:st-jk489e -->

```realization
CardPlacement.ticket("sign-up")
  <- sign-up
sign-up.move_before(pet-visits)
  <- Discovery with sign-up above pet-visits
```

*Then* Discovery shows sign-up above pet-visits <!-- id:st-18qt21 -->
*And* Discovery still shows sign-up above pet-visits when the [board](../../../space/kanban/.context/kanban-model.md#board) is read again <!-- id:st-r49yl5 -->

#### Scenario: Move a ticket above a ticket in another column <!-- id:sc-mzhqzv -->

*Given* the Discovery [column](../../../space/kanban/.context/kanban-model.md#column) shows the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) pet-visits In progress <!-- id:st-bhjp7o -->
*And* Hardening shows the ticket almost-shipped in its Done <!-- id:st-gecapj -->
*When* the Person moves pet-visits above almost-shipped <!-- id:st-b70st8 -->

```realization
CardPlacement.ticket("pet-visits")
  <- pet-visits
pet-visits.move_before(almost-shipped)
  -> self.moves.move_beside(almost-shipped)
  <- Hardening's Done with pet-visits above almost-shipped
```

*Then* Hardening shows pet-visits above almost-shipped in its Done <!-- id:st-av8exr -->
*And* Discovery no longer shows pet-visits <!-- id:st-cya6kf -->

#### Scenario: Close a ticket by moving it above a closed ticket <!-- id:sc-gmnonj -->

*Given* the Discovery [column](../../../space/kanban/.context/kanban-model.md#column) shows the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) pet-visits <!-- id:st-6lskvb -->
*And* Complete shows the closed ticket sign-up <!-- id:st-npl7ui -->
*When* the Person moves pet-visits above sign-up <!-- id:st-qel8tm -->

```realization
CardPlacement.ticket("pet-visits")
  <- pet-visits
pet-visits.move_before(sign-up)
  -> self.moves.move_beside(sign-up)
  <- Complete with pet-visits above sign-up
```

*Then* Complete shows pet-visits above sign-up <!-- id:st-fn1t1p -->

#### Scenario: Keep a backlog item where it was moved <!-- id:sc-cie07p -->

*Given* the Backlog shows the [backlog item](../../../space/kanban/.context/kanban-model.md#backlogitem--card) Gift cards above Returns and refunds <!-- id:st-i4ynk3 -->
*When* the Person moves Returns and refunds above Gift cards <!-- id:st-nyjm13 -->

```realization
BoardReads.backlog_item_called("Returns and refunds")
  <- Returns and refunds
Returns and refunds.move_before(Gift cards)
  <- the Backlog with Returns and refunds above Gift cards
```

*Then* the Backlog shows Returns and refunds above Gift cards <!-- id:st-h0szs4 -->
*And* the Backlog still shows Returns and refunds above Gift cards when the [board](../../../space/kanban/.context/kanban-model.md#board) is read again <!-- id:st-ydo2bv -->

## Story: Archive Ticket <!-- id:st-wbe7cd -->

#### Scenario: Archive a ticket off the board <!-- id:sc-cj37zo -->

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) pet-visits is In progress in Discovery with its story map generated <!-- id:st-fui45r -->
*When* the Person archives pet-visits <!-- id:st-l75qb0 -->
*Then* no [column](../../../space/kanban/.context/kanban-model.md#column) shows pet-visits <!-- id:st-fcv8dy -->
*And* its folder is in .sessions/_archive/pet-visits <!-- id:st-1q42d7 -->

#### Scenario: Refuse to archive a ticket the board does not have <!-- id:sc-d0ga2t -->

*Given* the [board](../../../space/kanban/.context/kanban-model.md#board) shows no [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) named no-such-ticket <!-- id:st-f1e94r -->
*When* the Person archives no-such-ticket <!-- id:st-h59pvt -->
*Then* the board says no ticket named 'no-such-ticket' on the board <!-- id:st-zcbb21 -->
*But* nothing is moved to .sessions/_archive <!-- id:st-uaj578 -->

#### Scenario: Archive a ticket that is open in its own worktree <!-- id:sc-t61im0 -->

> Test: heavy: space/kanban/ticket_work_heavy_spec.py 'that a ticket open in its own worktree, with work not saved, is archived'.

> Evidence: exploratory-testing defect gizmo-16. Evidence gap: no source says what becomes of an archived ticket's worktree and branch; this takes what closing with delete_worktree does, awaiting the person's decision.

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) pet-visits is open in its own worktree, with work nobody committed <!-- id:st-ewh6i1 -->
*When* the Person archives pet-visits <!-- id:st-fixohg -->
*Then* that work is committed on the branch pet-visits on origin <!-- id:st-fkxas7 -->
*And* pet-visits's worktree is gone <!-- id:st-s4q01w -->
*And* its folder is in .sessions/_archive/pet-visits <!-- id:st-n7axai -->

## Story: Delete Ticket <!-- id:st-xjmcav -->

### Evidence

| Source | Note |
|--------|------|
| `.sessions/session-board/ticket-enhancements.md` (commit b08bfe47e) | "Delete a ticket"; Delete on a card removes the ticket and its session folder |
| `space/kanban/ticket.py:352` | Observed: Archive is the nearest operation; there is no delete |
| Request, 2026-11-23 | A selected Backlog card offers Delete, which removes the item (its markdown file, or its folder for a parent) after one confirmation and redraws the Backlog without it. Observed before it: no delete on `BacklogItem`, and a backlog card offers only Edit text and Start |

The realizations name the operations these scenarios need; none of them exists yet, so each is Intended.

Evidence gap: the source does not say what becomes of a deleted ticket's branch and worktree; these scenarios leave them out.

#### Scenario: Delete a ticket and its session folder <!-- id:sc-6219ug -->

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) pet-visits is on the [board](../../../space/kanban/.context/kanban-model.md#board) <!-- id:st-2417q9 -->
*When* the Person deletes pet-visits <!-- id:st-xt0h67 -->

```realization
CardPlacement.ticket("pet-visits")
  <- pet-visits
pet-visits.delete()
  -> self.session.folder.remove()
  <- the board without pet-visits
```

*Then* no [column](../../../space/kanban/.context/kanban-model.md#column) shows pet-visits <!-- id:st-uq2ijk -->
*And* .sessions/pet-visits is gone <!-- id:st-00n2hw -->

#### Scenario: Refuse to delete a ticket the board does not have <!-- id:sc-1ao1hc -->

*Given* the [board](../../../space/kanban/.context/kanban-model.md#board) still shows no-such-ticket's card, but its session folder is gone <!-- id:st-26mf07 -->
*When* the Person deletes no-such-ticket <!-- id:st-m9cpel -->

```realization
CardPlacement.ticket("no-such-ticket")
  <- TicketNotFoundError: no ticket named 'no-such-ticket' on the board
```

*Then* the board says no ticket named 'no-such-ticket' on the board <!-- id:st-oo9o3a -->
*And* deleting no-such-ticket removes no other ticket's session folder <!-- id:st-n9an72 -->

#### Scenario: Delete a ticket that is open in its own worktree <!-- id:sc-jym6uc -->

> Test: heavy: space/kanban/ticket_work_heavy_spec.py 'that a ticket open in its own worktree, with work not saved, is deleted'.

> Evidence: exploratory-testing defect gizmo-16. Evidence gap, as the story's own: no source says what becomes of a deleted ticket's worktree and branch; this takes what closing with delete_worktree does, and keeps the branch, awaiting the person's decision.

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) pet-visits is open in its own worktree, with work nobody committed <!-- id:st-ccw3jq -->
*When* the Person deletes pet-visits <!-- id:st-b4azre -->
*Then* that work is committed on the branch pet-visits on origin <!-- id:st-jq79g2 -->
*And* pet-visits's worktree is gone <!-- id:st-zxqhkw -->
*And* .sessions/pet-visits is gone <!-- id:st-vzv43u -->

#### Scenario: Keep a ticket whole when its session folder cannot be removed <!-- id:sc-cf7418 -->

> Test: heavy, Windows: space/kanban/ticket_work_heavy_spec.py 'that a ticket whose session folder a running program holds open is deleted'.

> Evidence: exploratory-testing defect gizmo-09, as its second charter repeated it on Windows.

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) pet-visits is on the [board](../../../space/kanban/.context/kanban-model.md#board) <!-- id:st-s1eo1o -->
*And* a running program works in .sessions/pet-visits <!-- id:st-dy3gs4 -->
*When* the Person deletes pet-visits <!-- id:st-o6jwkr -->
*Then* the board says the session folder could not be removed, naming it <!-- id:st-nac6nz -->
*And* .sessions/pet-visits still holds its session.json and session.log <!-- id:st-qmejv2 -->
*And* pet-visits is still on the board <!-- id:st-21v6lx -->

#### Scenario: Delete a backlog item and its file <!-- id:sc-6r8ng0 -->

> Evidence: requested 2026-11-23, after the person had to delete share-read-only-projects-in-the-board-tools-spec from `.sessions/_backlog/` by hand: a selected Backlog card offers Delete, which removes the item after one confirmation.

*Given* the Backlog [column](../../../space/kanban/.context/kanban-model.md#column) shows the [backlog items](../../../space/kanban/.context/kanban-model.md#backlogitem--card) Gift cards and Returns and refunds <!-- id:st-ra5riv -->
*When* the Person deletes Gift cards <!-- id:st-lntqtx -->

```realization
BoardReads.backlog_item_called("Gift cards")
  <- Gift cards
Gift cards.delete()
  -> self._place.remove()
  <- the Backlog without Gift cards
```

*Then* the Backlog shows Returns and refunds and not Gift cards <!-- id:st-afitiv -->
*And* .sessions/_backlog/gift-cards.md is gone <!-- id:st-vxk06w -->

#### Scenario: Delete a parent backlog item with its children <!-- id:sc-j87uod -->

*Given* the [backlog item](../../../space/kanban/.context/kanban-model.md#backlogitem--card) Gift cards holds its child Returns and refunds <!-- id:st-b8i0xo -->
*When* the Person deletes Gift cards <!-- id:st-x6qmui -->
*Then* the Backlog shows neither Gift cards nor Returns and refunds <!-- id:st-qs9huz -->
*And* .sessions/_backlog/gift-cards is gone <!-- id:st-ww1mea -->

#### Scenario: Delete a child backlog item, keeping its parent <!-- id:sc-qknrlt -->

*Given* the [backlog item](../../../space/kanban/.context/kanban-model.md#backlogitem--card) Gift cards holds its child Returns and refunds <!-- id:st-765mao -->
*When* the Person deletes Returns and refunds <!-- id:st-gw9qj0 -->
*Then* the Backlog shows Gift cards with no children <!-- id:st-2kbgvw -->
*And* .sessions/_backlog/gift-cards/gift-cards.md is still there <!-- id:st-nzmxoz -->

## Story: Comment On Ticket <!-- id:st-cssxmb -->

Requested (2026-12-01): a right-click on a ticket's card, as on a violation in its report and on lines in the Files app, offers Add comment, which sends the person's comment to the chat with the ticket and its context; a comment made shows as a marker dot by its state. The comment box is the one the Files app comments on lines with: Enter adds the comment and sends it, Add keeps it unsent, and a sent comment shows its state until the chat has worked on it.

#### Scenario: Comment on a ticket and send it to the chat <!-- id:sc-4c54sg -->

*Given* the ticket checkout-flow's session folder holds checkout-flow.md with the text Pay for the basket. <!-- id:st-1caffl -->
*And* a chat is connected <!-- id:st-mfzmaq -->
*When* the Person comments Split out the refunds on checkout-flow and sends it <!-- id:st-73h287 -->

```realization
Board.show()
  -> checkout-flow.prompts
     -> TicketPrompts.comment_subject
  <- ticket checkout-flow, and what it is: its name, title, stage, and text
Board page: right-click checkout-flow's card, CommentableView -> Add comment -> CommentComposerView, Add and send
  -> TicketComments.composingOn(subject).addAndSend('Split out the refunds')
     -> FileComments.add_about(subject.anchor, subject.about, 'Split out the refunds')
     -> FileComments.send(subject.anchor, the ticket's chat)
        -> Chat.mailbox.queue('fill', the comment's prompt and session=.sessions/checkout-flow/session.json)
```

*Then* the chat's prompt is filled with one message, for the person to edit and send, holding the comment Split out the refunds <!-- id:st-4odciv -->
*And* the message names the ticket checkout-flow, its title Checkout flow, the stage it is in, its text Pay for the basket., and checkout-flow's session <!-- id:st-du2q6l -->
*And* checkout-flow shows the comment as sent <!-- id:st-r5hp9n -->

#### Scenario: Keep a comment on a ticket without sending it <!-- id:sc-j8olro -->

*Given* the ticket checkout-flow <!-- id:st-vbi9sr -->
*When* the Person comments Split out the refunds on checkout-flow and only adds it <!-- id:st-x3i6rf -->

```realization
TicketComments.composingOn(subject).add('Split out the refunds')
  -> FileComments.add_about(subject.anchor, subject.about, 'Split out the refunds')
```

*Then* checkout-flow's session keeps the comment on checkout-flow, not sent <!-- id:st-csxo96 -->
*And* the chat receives nothing <!-- id:st-fcbsto -->

#### Scenario: Send a kept comment on a ticket later <!-- id:sc-9b0uzm -->

*Given* the Person commented Split out the refunds on checkout-flow, not sent <!-- id:st-2ccgse -->
*And* a chat is connected <!-- id:st-ucyafq -->
*When* the Person sends that comment <!-- id:st-f5ds45 -->

```realization
Board page: the comment's marker on checkout-flow's card -> CommentCardView, Send
  -> TicketComments.send('ticket checkout-flow')
     -> FileComments.send('ticket checkout-flow', the ticket's chat)
```

*Then* the chat's prompt is filled with one message holding the comment Split out the refunds and the ticket checkout-flow <!-- id:st-38yank -->
*And* checkout-flow shows the comment as sent <!-- id:st-h034gv -->

#### Scenario: Send a ticket's comment to the chat that has its session open <!-- id:sc-9s27lz -->

Reported (2026-12-02): the board found a ticket's chat by the chat's title, so pml-web's main named a chat titled main in another repository. A ticket's chat is found by the chat's id and folder only.

*Given* the ticket billing-report <!-- id:st-aqwp4n -->
*And* a chat working in the project's own folder has billing-report's session open, and no chat is picked <!-- id:st-e88poa -->
*When* the Person comments Split out the invoices on billing-report and sends it <!-- id:st-x6lkiw -->

```realization
Board.show()
  -> billing-report.chat
     -> TicketCheckout.chat
        -> BoardReads.chat_with_session_open('billing-report')
           -> OpenSessions.name_for(chat.id)
  <- working_chat: that chat's id
TicketComments.send('ticket billing-report')
  -> TicketChat.sendComment(chat => FileComments.send('ticket billing-report', chat))
     -> Chat.mailbox.queue('fill', the comment's prompt)
```

*Then* that chat's prompt is filled with one message holding the comment Split out the invoices <!-- id:st-5txar2 -->
*And* billing-report shows the comment as sent <!-- id:st-y4zyq6 -->

#### Scenario: Send a ticket's comment to its chat after the cdd server restarted <!-- id:sc-g0az2f -->

Reported (2026-12-02): after a repin restarted the cdd server, an idle chat whose mod was loaded had missed its check-ins, and Send failed with the chat not connected.

*Given* the ticket checkout-flow <!-- id:st-rktzul -->
*And* a chat is connected <!-- id:st-bvoal0 -->
*And* the chat has missed its check-ins for 8 seconds, as while the cdd server restarted <!-- id:st-y2u8iz -->
*When* the Person comments Split out the refunds on checkout-flow and sends it <!-- id:st-pzlrfk -->

```realization
TicketComments.send('ticket checkout-flow')
  -> FileComments.send('ticket checkout-flow', the picked chat)
     -> Chat.mailbox.queue('fill', the comment's prompt)
        -> Chat.is_connected: checked in less than CHAT_GONE_SECONDS ago
Chat.check_in()  (the chat's next check-in)
  <- the comment
```

*Then* the chat's prompt is filled with one message holding the comment Split out the refunds, once it checks in again <!-- id:st-pgi1mv -->
*And* checkout-flow shows the comment as sent <!-- id:st-pblxe7 -->

#### Scenario: Ask for a chat when a ticket's comment has none to go to <!-- id:sc-xilrgn -->

Reported (2026-12-02): with no chat on the ticket and none picked, Send named the ticket as the chat, and cdd said the chat domain-objects-stop-calling-repositories was not connected.

*Given* the ticket checkout-flow <!-- id:st-ukd8us -->
*And* a chat is connected, but no chat works on checkout-flow and none is picked <!-- id:st-ncqmhh -->
*When* the Person comments Split out the refunds on checkout-flow and sends it <!-- id:st-bbw471 -->

```realization
TicketComments.send('ticket checkout-flow')
  -> TicketChat.sendComment(...)
     -> ChatClient.ask('No chat works on checkout-flow yet: open its chat from its card, or pick one in the chat list.')
```

*Then* a toast says No chat works on checkout-flow yet: open its chat from its card, or pick one in the chat list. <!-- id:st-zmjotm -->
*And* the chat receives nothing <!-- id:st-jtxhh2 -->
*And* checkout-flow shows the comment as not sent <!-- id:st-rtrev3 -->

#### Scenario: Clear a ticket's comment once the chat has worked on it <!-- id:sc-10oeit -->

*Given* the Person sent the comment Split out the refunds on checkout-flow to the chat <!-- id:st-t17a03 -->
*And* the chat's turn that worked on it has ended <!-- id:st-2ebuiy -->
*When* the Person clears the processed comments <!-- id:st-r0y63f -->

```realization
FileComments.clear_processed()
  -> SubjectComment.state
     -> Chat.mailbox.message(its message)
  <- every comment not yet processed
```

*Then* checkout-flow's session keeps no comment on checkout-flow <!-- id:st-6fx7ab -->

## Story: Tag Ticket Session <!-- id:st-crwdyo -->

### Evidence

| Source | Note |
|--------|------|
| `.sessions/_backlog/maintain-tickets-on-board.md` | "tagging sessions" |
| `space/session/sessions.py:276` | Observed: `session.json` holds no tags |

The realizations name the operations these scenarios need; none of them exists yet, so each is Intended.

#### Scenario: Tag a ticket's session <!-- id:sc-xj9fag -->

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) pet-visits has no tags <!-- id:st-c5e856 -->
*When* the Person tags pet-visits' [session](../../../space/kanban/.context/kanban-model.md#session) with billing <!-- id:st-0cnqev -->

```realization
CardPlacement.ticket("pet-visits")
  <- pet-visits
pet-visits.tag("billing")
  -> self.session.add_tag("billing")
  <- pet-visits tagged billing
```

*Then* pet-visits' card shows the tag billing <!-- id:st-q3ev8u -->
*And* pet-visits' session.json holds the tag billing <!-- id:st-5weu9e -->

#### Scenario: Add a second tag <!-- id:sc-9aby9x -->

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) pet-visits is tagged billing <!-- id:st-0y1yqe -->
*When* the Person tags pet-visits' [session](../../../space/kanban/.context/kanban-model.md#session) with urgent <!-- id:st-l8lg2n -->

```realization
CardPlacement.ticket("pet-visits")
  <- pet-visits
pet-visits.tag("urgent")
  -> self.session.add_tag("urgent")
  <- pet-visits tagged billing and urgent
```

*Then* pet-visits' card shows the tags billing and urgent <!-- id:st-krei38 -->

## Story: Keep Every Change To Session Record <!-- id:st-wmdh20 -->

### Evidence

| Source | Note |
|--------|------|
| The person, 2026-11-22 | "one lock for every session.json update, so two chats or processes changing one session's record at once each keep their change" |
| `space/session/session_record.py` `SessionRecord.update`, before the fix | it read the record, changed it and wrote it with nothing held, so the later of two writes dropped the earlier: four processes each recording twelve modules' test tiers left 12 of the 48 (`space/session/session_record_processes_heavy_spec.py`, run before the fix) |
| `harness/installation/json_file.py` `JsonFile.held` | "a killed holder blocks nobody, and the lock file it leaves holds nothing" |

#### Scenario: Keep the changes two chats make to one ticket at the same moment <!-- id:sc-x8cf5f -->

Observed (`space/session/session_record_processes_heavy_spec.py`, four real processes; `space/session/session_record_spec.py`, four callers in one process).

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) pet-visits is tagged billing <!-- id:st-1biipi -->
*When* one chat tags pet-visits' [session](../../../space/kanban/.context/kanban-model.md#session) with urgent and another tags it with legal at the same moment <!-- id:st-yu57hp -->
*Then* pet-visits' `session.json` holds the tags billing, urgent and legal <!-- id:st-r1u5r7 -->
  *And* neither chat's change is refused <!-- id:st-yd7mp0 -->

#### Scenario: Make a change wait for the change that holds the record <!-- id:sc-l0pxt8 -->

Observed (`session_record_spec.py`).

*Given* a change to pet-visits' title holds its `session.json` <!-- id:st-nkq1fo -->
*When* another chat tags pet-visits with urgent before the first change is written <!-- id:st-tbns3h -->
*Then* the tag waits for the first change <!-- id:st-pex8z7 -->
  *And* `session.json` holds the new title and the tag urgent <!-- id:st-b3rwyg -->

#### Scenario: Take the next change at once after the holder is killed <!-- id:sc-epz3si -->

Observed (`session_record_processes_heavy_spec.py`).

*Given* a process holding pet-visits' `session.json` for a change is killed before it writes <!-- id:st-2769ok -->
*When* another chat tags pet-visits with urgent <!-- id:st-vjqeh2 -->
*Then* `session.json` held what it held before the killed change <!-- id:st-c0uqik -->
  *And* the tag is kept at once, not after the wait a held record allows <!-- id:st-y8iraj -->

#### Scenario: Refuse to change a session.json left half written <!-- id:sc-hz1jl4 -->

Observed (`session_record_processes_heavy_spec.py`, `session_record_spec.py`).

*Given* pet-visits' `session.json` ends partway through its title <!-- id:st-f3fgrs -->
*When* a chat tags pet-visits with urgent <!-- id:st-q0ex61 -->
*Then* the change is refused, naming `session.json` as not a readable JSON object <!-- id:st-xnt3l0 -->
  *And* the file is left as it is for a person to repair, never read as empty and written over <!-- id:st-1wrju9 -->

#### Scenario: Change the record itself when a killed writer left its staged text beside it <!-- id:sc-m744fi -->

Observed (`session_record_spec.py`).

*Given* a killed writer left `session.json.4242.1.tmp`, half written, beside pet-visits' `session.json` <!-- id:st-3iriam -->
*When* a chat tags pet-visits with urgent <!-- id:st-n42eos -->
*Then* `session.json` holds its title and the tag urgent <!-- id:st-zfcqjw -->

- **A holder that never lets go:** a change that waits 30 seconds for a live holder is refused, naming the file as held by another caller (`JsonFile.held`, *JsonFileBusy*, covered for the mechanism in `harness/installation/json_file_spec.py`); the record is not changed.
- **A session with no folder yet:** a session with no folder yet has its folder made by the first change, which holds the lock file made beside the new `session.json`.
