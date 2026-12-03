---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Show Tickets On Board <!-- id:ep-p8mhur -->

## Story: Open Board <!-- id:st-tq270i -->

#### Scenario: Open the board on a project <!-- id:sc-a1q97p -->

*Given* the [board](../../../../space/kanban/.context/kanban-model.md#board) of project cdd-board-surface-fixture shows 9 [tickets](../../../../space/kanban/.context/kanban-model.md#ticket--card) <!-- id:st-cbnot0 -->
*And* its [session](../../../../space/kanban/.context/kanban-model.md#session) checkout-flow, titled Checkout flow, is the active [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) <!-- id:st-7119l4 -->
*When* the Person opens the session board at http://127.0.0.1:8778 <!-- id:st-mh7dr5 -->
*Then* the header reads cdd-board-surface-fixture · 10 tickets · active: Checkout flow <!-- id:st-tkg0lk -->
*And* the session board reads the [board](../../../../space/kanban/.context/kanban-model.md#board) again every two seconds <!-- id:st-lsanf4 -->

#### Scenario: Find the board from a chat <!-- id:sc-p9u2x5 -->

*Given* a Claude Code chat has the cdd-board mod loaded <!-- id:st-k0esmd -->
*When* the Person asks the chat where the session board is <!-- id:st-nidiln -->
*Then* the chat answers The board is at http://127.0.0.1:8778/?project=<the chat's repository folder>, and starts the board first when nothing answers on that port <!-- id:st-8c64gg -->
*And* the board shows that repository's tickets, whichever repository the board server was started from <!-- id:st-tk2jmv -->

## Story: Display Board <!-- id:st-r14sv5 -->

#### Scenario: Draw the columns of the board <!-- id:sc-67bvgv -->

*Given* a [board](../../../../space/kanban/.context/kanban-model.md#board) with the Stories, DDD, and UX [practices](../../../../space/kanban/.context/kanban-model.md#practiceguidance) chosen <!-- id:st-e33mla -->
*When* the session board reads the [board](../../../../space/kanban/.context/kanban-model.md#board) <!-- id:st-snmukg -->
*Then* the [columns](../../../../space/kanban/.context/kanban-model.md#column) read Backlog, Discovery, Specification, Implementation, Hardening, and Complete, in that order <!-- id:st-2l13kv -->
*And* each [stage](../../../../space/kanban/.context/kanban-model.md#stage--column) shows an In progress list and a Done list <!-- id:st-1sofi2 -->
*And* the Discovery [stage](../../../../space/kanban/.context/kanban-model.md#stage--column) requires story_map, bounded_context, and ia, each through Generate and Validate <!-- id:st-y8v402 -->

#### Scenario: Show the other tickets when one ticket's session file does not read <!-- id:sc-yjgi1t -->

> Test: see-work-on-session-board.story.shared.py, replayed by the domain spec; unit: space/kanban/kanban_tools_spec.py; the page's notice: see-work-on-session-board.story.ui.spec.ts and space/kanban/app/src/kanban/board/board-page.spec.ts.

> Evidence: exploratory-testing defect pixel-07. One session.json cut off half way took every card off the board.

*Given* the [session](../../../../space/kanban/.context/kanban-model.md#session) folder .sessions/broken holds a session.json that is not JSON <!-- id:st-gvrthm -->
*And* the [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) pet-visits is on the [board](../../../../space/kanban/.context/kanban-model.md#board) <!-- id:st-2vqxyj -->
*When* the session board reads the board <!-- id:st-9tv0bo -->
*Then* pet-visits shows in Discovery <!-- id:st-8lo72e -->
*And* no column shows broken <!-- id:st-4cc5fn -->
*And* the board names .sessions/broken/session.json as a file it could not read, with what is wrong in it <!-- id:st-y3t4at -->
*When* the Person tags broken's session with billing <!-- id:st-l614v8 -->
*Then* the board says .sessions/broken/session.json is not a readable JSON object <!-- id:st-76bn7r -->
*And* that file is as it was <!-- id:st-n40l91 -->

#### Scenario: Keep the newer board when an older read answers late <!-- id:sc-dn40fn -->

*Given* the [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) move-me is In progress in the Discovery [stage](../../../../space/kanban/.context/kanban-model.md#stage--column) <!-- id:st-qb6ux2 -->
*And* a read of the [board](../../../../space/kanban/.context/kanban-model.md#board) is still waiting for its answer <!-- id:st-xatp2f -->
*And* another chat has moved move-me into Discovery's Done <!-- id:st-s3k5xf -->
*When* the session board reads the [board](../../../../space/kanban/.context/kanban-model.md#board) again <!-- id:st-kiihf8 -->
*Then* the session board shows move-me in Discovery's Done even though the older read answered last <!-- id:st-mnouru -->

#### Scenario: Announce a ticket that moved <!-- id:sc-xc0qu5 -->

*Given* the session board shows the [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) move-me In progress in Discovery <!-- id:st-3901do -->
*When* another chat moves move-me into Discovery's Done <!-- id:st-1ggu3n -->
*Then* a toast says Move me moved to Discovery · Done <!-- id:st-o0egxc -->

#### Scenario: Move a ticket into Hardening <!-- id:sc-0vfzfu -->

> Walked by hand on 2026-11-24 (Flow A), on a board of the throwaway project board-sandbox served by the dev lane at f65c11a24; the screens are in [walks/hardening/](walks/hardening/). Not yet captured in a browser story test.

> Evidence: a board served by a cdd server that has no Hardening stage, such as a stable lane older than the stage, draws no Hardening column and shows a ticket whose session log moved it into Hardening In progress in Discovery.

*Given* the session board shows the [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) second-spec In progress in Specification, and almost-shipped in Hardening's Done ([screen](walks/hardening/1-given-board-with-hardening.png)) <!-- id:st-lzgxsc -->
*When* the Person drags second-spec into Hardening's In progress <!-- id:st-y6rqe0 -->
*Then* second-spec shows In progress in the Hardening [stage](../../../../space/kanban/.context/kanban-model.md#stage--column), between Implementation and Complete <!-- id:st-0vzje0 -->
*And* a toast says Second spec moved to Hardening · In progress ([screen](walks/hardening/2-when-dragged-into-hardening.png)) <!-- id:st-l91m0j -->
*And* the ticket's details read Hardening · in progress, with Stories hardening and BDD hardening under the Hardening head and no hardening [fidelity](../../../../space/kanban/.context/kanban-model.md#fidelityguidance) for DDD, UX, or Clean Engineering <!-- id:st-1nvnie -->
*When* the Person presses second-spec's card <!-- id:st-mhwvlm -->
*Then* the card lists Stories hardening and BDD hardening as its work in the stage ([screen](walks/hardening/3-then-card-shows-hardening-fidelities.png)) <!-- id:st-87jki7 -->
*When* the Person drags second-spec into Hardening's Done <!-- id:st-hvy53d -->
*Then* second-spec shows in Hardening's Done, below almost-shipped <!-- id:st-ogvi85 -->
*And* a toast says Second spec moved to Hardening · Done ([screen](walks/hardening/4-when-moved-to-hardening-done.png)) <!-- id:st-yla1sp -->
*And* the catalog's board shows a Hardening column with hardening for Stories and BDD ([screen](walks/hardening/5-catalog-board-hardening-column.png)), and its approach page shows Hardening between Implement and Validate ([screen](walks/hardening/6-catalog-approach-hardening-stage.png)) <!-- id:st-49vmr4 -->

#### Scenario: Announce a fidelity done <!-- id:sc-ogllbd -->

*Given* the [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) billing-report has the story_map [fidelity](../../../../space/kanban/.context/kanban-model.md#fidelityguidance) generated and validated with no violations <!-- id:st-ak8q5y -->
*When* a clean validate of stories-story-map is written to billing-report's [session log](../../../../space/kanban/.context/kanban-model.md#session) <!-- id:st-ypqunz -->
*Then* a toast says stories-story-map done on billing-report <!-- id:st-dh4ylo -->

## Story: Display Backlog Items As Tickets <!-- id:st-5m7ox2 -->

#### Scenario: Show each idea file in the Backlog <!-- id:sc-dbcac7 -->

*Given* the [repository](../../../../space/kanban/.context/kanban-model.md#repo)'s .sessions/_backlog/ holds search-the-catalog.md headed Search the catalog with the text An idea. <!-- id:st-vtt0vo -->
*When* the session board reads the [board](../../../../space/kanban/.context/kanban-model.md#board) <!-- id:st-gck4fj -->
*Then* the Backlog [column](../../../../space/kanban/.context/kanban-model.md#column) shows the [backlog item](../../../../space/kanban/.context/kanban-model.md#backlogitem--card) Search the catalog <!-- id:st-w01nd2 -->
*And* selecting it shows its text An idea. in the details <!-- id:st-szv30q -->
*And* its last activity is when search-the-catalog.md last changed <!-- id:st-pw13o7 -->

#### Scenario: Show a ticket kept in the Backlog under its own file <!-- id:sc-peyi0y -->

*Given* the Backlog folder holds the folder gift-cards with its session log and gift-cards.md headed Gift cards <!-- id:st-3hjhfr -->
*And* gift-cards.md holds the text Sell them at the till. <!-- id:st-ca53mv -->
*When* the session board reads the [board](../../../../space/kanban/.context/kanban-model.md#board) <!-- id:st-j751it -->
*Then* the Backlog [column](../../../../space/kanban/.context/kanban-model.md#column) shows one [backlog item](../../../../space/kanban/.context/kanban-model.md#backlogitem--card) Gift cards with the text Sell them at the till. <!-- id:st-81rmve -->
*But* no [stage](../../../../space/kanban/.context/kanban-model.md#stage--column) shows a [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) for gift-cards <!-- id:st-3aglod -->

#### Scenario: Name an item that has no heading by its file name <!-- id:sc-2g805t -->

*Given* the Backlog folder holds returns-and-refunds.md with no # heading <!-- id:st-uvyv95 -->
*When* the session board reads the [board](../../../../space/kanban/.context/kanban-model.md#board) <!-- id:st-9y9yzp -->
*Then* the Backlog [column](../../../../space/kanban/.context/kanban-model.md#column) shows the [backlog item](../../../../space/kanban/.context/kanban-model.md#backlogitem--card) Returns and refunds <!-- id:st-7bg5e1 -->

## Story: Display Ticket Card <!-- id:st-is406m -->

#### Scenario: Show every work session as a ticket <!-- id:sc-xot83u -->

*Given* the [repository](../../../../space/kanban/.context/kanban-model.md#repo)'s .sessions/ holds the work [sessions](../../../../space/kanban/.context/kanban-model.md#session) pet-visits and sign-up, the closed session browse-pets, main, and the archived session old-spike <!-- id:st-nekg6u -->
*When* the session board reads the [board](../../../../space/kanban/.context/kanban-model.md#board) <!-- id:st-xxvvzi -->
*Then* the Discovery [stage](../../../../space/kanban/.context/kanban-model.md#stage--column) shows the [tickets](../../../../space/kanban/.context/kanban-model.md#ticket--card) main, Pet visits, and Sign up <!-- id:st-p53fne -->
*And* the Complete [column](../../../../space/kanban/.context/kanban-model.md#column) shows Browse pets <!-- id:st-ikc4v3 -->
*But* old-spike is not on the board <!-- id:st-tp20tm -->

#### Scenario: Draw the card's title, age, and fidelity segments <!-- id:sc-rt9o4k -->

*Given* the [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) checkout-flow, titled Checkout flow, last worked on at 2026-11-01T10:00:00Z <!-- id:st-f6mmjz -->
*And* its story_map [fidelity](../../../../space/kanban/.context/kanban-model.md#fidelityguidance) has violations and its other Discovery fidelities are not started <!-- id:st-ixl6kp -->
*When* the session board draws checkout-flow's [card](../../../../space/kanban/.context/kanban-model.md#card) 13 hours later <!-- id:st-sbgm02 -->
*Then* the card reads Checkout flow and 13 hours ago <!-- id:st-32n33s -->
*And* it shows one segment for each enabled Discovery fidelity, the story_map segment in the violations colour and the rest dim <!-- id:st-oglawx -->
*And* a violations link on the card opens the report <!-- id:st-3zajf9 -->

#### Scenario: Outline the active ticket <!-- id:sc-jjurc8 -->

*Given* the [repository](../../../../space/kanban/.context/kanban-model.md#repo)'s .sessions/session.json names checkout-flow as the open [session](../../../../space/kanban/.context/kanban-model.md#session) <!-- id:st-abwvzo -->
*When* the session board reads the [board](../../../../space/kanban/.context/kanban-model.md#board) <!-- id:st-ibqiw3 -->
*Then* the checkout-flow [card](../../../../space/kanban/.context/kanban-model.md#card) has a thick orange outline <!-- id:st-014pz0 -->
*And* the header names Checkout flow as active <!-- id:st-cdg6or -->

#### Scenario: Name the active ticket on the chat's status line <!-- id:sc-cat3ax -->

*Given* checkout-flow is the active [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card), in Discovery, with violations on stories-story-map <!-- id:st-qjjmpr -->
*When* a turn in a chat with the cdd-board mod loaded ends <!-- id:st-qa3zwj -->
*Then* the chat's status line reads checkout-flow · Discovery · next: stories-story-map · 1 with violations <!-- id:st-uz2w1m -->

## Story: Place Ticket In Column <!-- id:st-b7m1j0 -->

#### Scenario: Place a ticket in the stage of its latest move <!-- id:sc-q1vlsa -->

*Given* the [session log](../../../../space/kanban/.context/kanban-model.md#session) of the [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) second-spec ends with move Specification <!-- id:st-avgzuy -->
*When* the session board reads the [board](../../../../space/kanban/.context/kanban-model.md#board) <!-- id:st-8yy7bf -->
*Then* second-spec shows In progress in the Specification [stage](../../../../space/kanban/.context/kanban-model.md#stage--column) <!-- id:st-e8kxcg -->

#### Scenario: Place a ticket with no move in the stage of its latest work <!-- id:sc-akvfm1 -->

*Given* the [session log](../../../../space/kanban/.context/kanban-model.md#session) of the [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) pet-visits has one line, generate /work/ux ux mockup html ux <!-- id:st-kw3ysd -->
*But* it has no move line <!-- id:st-lh94jh -->
*When* the session board reads the [board](../../../../space/kanban/.context/kanban-model.md#board) <!-- id:st-rhyud5 -->
*Then* pet-visits shows in the Specification [stage](../../../../space/kanban/.context/kanban-model.md#stage--column) <!-- id:st-icl67n -->

#### Scenario: Follow work into a later stage <!-- id:sc-ccbizt -->

*Given* a person moved pet-visits into Discovery <!-- id:st-gcnv6o -->
*And* pet-visits' ux mockup was generated after that move <!-- id:st-oaoebq -->
*When* the session board reads the [board](../../../../space/kanban/.context/kanban-model.md#board) <!-- id:st-h298tg -->
*Then* pet-visits shows in the Specification [stage](../../../../space/kanban/.context/kanban-model.md#stage--column) <!-- id:st-obqzgu -->

#### Scenario: Keep a person's move until the next work <!-- id:sc-rlzd3c -->

*Given* pet-visits' ux mockup was generated <!-- id:st-vrbzor -->
*And* a person then moved pet-visits back into Discovery <!-- id:st-33ump0 -->
*When* the session board reads the [board](../../../../space/kanban/.context/kanban-model.md#board) <!-- id:st-i9eny6 -->
*Then* pet-visits shows in the Discovery [stage](../../../../space/kanban/.context/kanban-model.md#stage--column) <!-- id:st-4o48g7 -->

#### Scenario: Follow work back into an earlier stage <!-- id:sc-bn6fit -->

*Given* a person moved pet-visits into Implementation <!-- id:st-yw2jpn -->
*And* pet-visits' ux mockup was generated after that move <!-- id:st-dll5as -->
*When* the session board reads the [board](../../../../space/kanban/.context/kanban-model.md#board) <!-- id:st-yx5px6 -->
*Then* pet-visits shows in the Specification [stage](../../../../space/kanban/.context/kanban-model.md#stage--column) <!-- id:st-q8x2km -->

#### Scenario: Place a ticket with no move in the earliest stage it has work in <!-- id:sc-xy1p5q -->

> From `story_tests/move-work-forward-on-session-board/see-work-on-session-board/show-tickets-on-board/display-ticket-card/display_ticket_card_story.test.py`, generated 2026-11-16 from the story test's code.

*Given* the [session log](../../../../.context/kanban-model.md#session) of the [ticket](../../../../.context/kanban-model.md#ticket--card) pet-visits has one line, generate /work/ux ux mockup html ux <!-- id:st-ymcnu6 -->  
  *But* it has no move line <!-- id:st-oz6kog -->  
*When* the session board reads the [board](../../../../.context/kanban-model.md#board) <!-- id:st-pcjnf6 -->  
*Then* pet-visits shows in the Specification [stage](../../../../.context/kanban-model.md#stage--column) <!-- id:st-6mwsfq -->
