---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Open Ticket Sessions <!-- id:ep-qk4u92 -->

### Domain terms

- ++ticket chat++ — the Claude Code chat a ticket's session ran in.

## Story: Open Ticket Session <!-- id:st-kq6tsc -->

#### Scenario: Open a new ticket <!-- id:sc-kbl85q -->

*Given* checkout-flow is the active [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) <!-- id:st-g06t6t -->
*When* the Person opens a new ticket titled Pet visits <!-- id:st-77ibnm -->
*Then* pet-visits is In progress in Discovery, titled Pet visits <!-- id:st-e5pjm9 -->
*And* its next step is Generate on stories-story-map <!-- id:st-nrjmrl -->
*And* checkout-flow is still the active ticket <!-- id:st-f2syrs -->

#### Scenario: Ask a chat to open a ticket <!-- id:sc-7a3069 -->

*Given* a chat is connected to the session board <!-- id:st-k4prfb -->
*When* the Person asks for a new ticket from the board's header <!-- id:st-c978u6 -->
*Then* the chat's prompt holds Open a new ticket with ticket.create, titled: for the Person to finish <!-- id:st-66rcdb -->

#### Scenario: Keep + Ticket off with no chat <!-- id:sc-lv6yzj -->

*Given* no chat is connected to the session board <!-- id:st-ezcde8 -->
*When* the session board draws its header <!-- id:st-gehn74 -->
*Then* + Ticket is off <!-- id:st-g28mbl -->

#### Scenario: Open a ticket on a folder of the repository <!-- id:sc-8qppy6 -->

*Given* the [repository](../../../../space/kanban/.context/kanban-model.md#repo) has the folder src/billing <!-- id:st-c560b0 -->
*When* the Person opens a ticket titled Billing report on src/billing <!-- id:st-yeywis -->
*Then* billing-report's [session](../../../../space/kanban/.context/kanban-model.md#session) works in src/billing <!-- id:st-0yknb0 -->
*And* the details show its workpath as src/billing <!-- id:st-rnh1cc -->

#### Scenario: A press on a card only selects it <!-- id:sc-ezgsqc -->

*Given* checkout-flow has no worktree and no chat <!-- id:st-e32fqd -->
*When* the Person presses checkout-flow's card <!-- id:st-eyrwbh -->
*Then* checkout-flow is selected <!-- id:st-7r4tl0 -->
*But* no worktree is created and no chat is opened; its card's chat button opens them <!-- id:st-ysx6g8 -->

#### Scenario: Ask for a chat rather than send to an unrelated one <!-- id:sc-xju6n9 -->

*Given* no chat works on checkout-flow and none is picked <!-- id:st-eo08w5 -->
*When* the Person writes checkout-flow's handoff from its card <!-- id:st-1s3hfq -->
*Then* nothing is sent <!-- id:st-jy6u1j -->
*And* a toast asks to open checkout-flow's chat or pick one in the chat list <!-- id:st-4iojco -->

## Story: Choose Ticket Workpath And Roots <!-- id:st-hbu9l7 -->

#### Scenario: Choose a ticket's workpath <!-- id:sc-v7i2yb -->

*Given* checkout-flow works on the whole [repository](../../../../space/kanban/.context/kanban-model.md#repo) <!-- id:st-xhx2qd -->
*And* the repository has src/billing and src/visits under src <!-- id:st-ybzquc -->
*When* the Person browses src for checkout-flow's workpath <!-- id:st-gvhvf1 -->
*Then* the roots dialog lists src/billing and src/visits <!-- id:st-6oeibb -->
*When* the Person chooses src/visits as checkout-flow's workpath <!-- id:st-rhu0ox -->
*Then* checkout-flow's workpath reads src/visits <!-- id:st-cux5wj -->
*And* each practice's default practice root sits under src/visits <!-- id:st-k6wjl4 -->

#### Scenario: Choose one practice's root and go back to its default <!-- id:sc-bhabmo -->

*Given* checkout-flow's Stories [practice](../../../../space/kanban/.context/kanban-model.md#practiceguidance) writes under its default root <!-- id:st-a8vvnq -->
*When* the Person chooses src/billing for checkout-flow's Stories root <!-- id:st-48c2cb -->
*Then* the Stories root reads src/billing, chosen by the Person <!-- id:st-eeqsux -->
*And* every other practice stays on its default root <!-- id:st-v20c09 -->
*When* the Person puts Stories back on its default root <!-- id:st-g5y6o7 -->
*Then* the Stories root is the default again <!-- id:st-3afirf -->

#### Scenario: Choose a ticket's root <!-- id:sc-wep1nw -->

> From `story_tests/move-work-forward-on-session-board/steer-ticket-sessions/steer-ticket-sessions.story.shared.py`, generated 2026-11-16 from the story test's code.

*Given* checkout-flow works on the whole repository <!-- id:st-p7teza -->  
  *And* the repository has src/billing and src/visits under src <!-- id:st-9xuzs3 -->  
*When* the Person browses src for checkout-flow's root <!-- id:st-fle1k7 -->  
*Then* the roots dialog lists src/billing and src/visits <!-- id:st-5bifm2 -->  
*When* the Person chooses src/visits as checkout-flow's root <!-- id:st-jkpeyx -->  
*Then* checkout-flow's root reads src/visits <!-- id:st-4ly623 -->  
  *And* each practice's default root sits under src/visits <!-- id:st-mq2fj2 -->

## Story: Refuse Unusable Ticket Title <!-- id:st-arv507 -->

#### Scenario: Refuse a title that gives a ticket no name <!-- id:sc-c7q71l -->

> Test: steer-ticket-sessions.story.shared.py, replayed by the domain spec.

> Evidence: exploratory-testing defect gizmo-04. A ticket's name is its title's letters a to z and digits, joined by hyphens (`Name.title_slug`); the page already keeps Add off with no title.

*Given* the [board](../../../../space/kanban/.context/kanban-model.md#board) shows checkout-flow <!-- id:st-5330zy -->
*When* the Person opens a new ticket whose title is empty, or 日本語 <!-- id:st-9h6ngi -->
*Then* the board says the title gives no name, naming the title <!-- id:st-zth1yx -->
*And* no session file is written in .sessions itself <!-- id:st-9kqz3l -->

#### Scenario: Refuse a title whose name a ticket already has <!-- id:sc-1ds9ms -->

> Test: steer-ticket-sessions.story.shared.py, replayed by the domain spec.

> Evidence: exploratory-testing defect gizmo-05. The second ticket was answered as made while the first one's title was written over.

*Given* the [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) pet-visits is titled Pet visits <!-- id:st-w548i3 -->
*When* the Person opens a new ticket titled PET VISITS <!-- id:st-g52193 -->
*Then* the board says a ticket named pet-visits already exists <!-- id:st-v27xm9 -->
*And* pet-visits is still titled Pet visits <!-- id:st-grphhl -->
*When* the Person opens a new ticket titled main <!-- id:st-aojaqt -->
*Then* the board says a ticket named main already exists <!-- id:st-q7rqee -->

#### Scenario: Refuse a title too long for a name <!-- id:sc-6b1r9n -->

> Test: steer-ticket-sessions.story.shared.py, replayed by the domain spec.

> Evidence: exploratory-testing defect gizmo-06. Evidence gap: no source gives the limit; 64 characters is `NAME_LENGTH_LIMIT`, awaiting the person's decision.

*Given* the [board](../../../../space/kanban/.context/kanban-model.md#board) shows checkout-flow <!-- id:st-g0x840 -->
*When* the Person opens a new ticket whose title makes a name longer than 64 characters <!-- id:st-wkdifq -->
*Then* the board says the title makes too long a name, naming the limit <!-- id:st-m6sae7 -->
*And* no session folder is made for it <!-- id:st-slo80g -->

## Story: Open Ticket Chat On Session Open <!-- id:st-2qss67 -->

### Evidence

| Source | Note |
|--------|------|
| `.sessions/_backlog/suggest-the-next-step.md` | "open associated chat on session open / manually" |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario: Making a ticket active opens its chat <!-- id:sc-z0u8hd -->

*Given* checkout-flow is the active ticket <!-- id:st-8mbat1 -->  
  *And* billing-report has a ticket chat <!-- id:st-64xmii -->  
*When* the Person makes billing-report the active ticket on the board <!-- id:st-ex775p -->  
*Then* billing-report's chat opens in the chat panel with the session <!-- id:st-fqvbt6 -->  
  *And* the chat panel shows billing-report's last messages <!-- id:st-v5xoov -->
