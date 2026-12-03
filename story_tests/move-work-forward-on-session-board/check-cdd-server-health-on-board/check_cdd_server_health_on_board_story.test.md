---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Check CDD Server Health On Board <!-- id:ep-hav8ga -->

Story map: [Check CDD Server Health On Board](../../../.context/story-map.md#e-check-cdd-server-health-on-board). These scenarios were split from Display Board, which held eleven (`story-scenarios-at-most-seven`), on 2026-11-24; their text is as it was there. Their story tests stay where they ran: the browser tier in `see-work-on-session-board/see-work-on-session-board.story.ui.spec.ts`, and the Python story tests in this folder's `display-board-server-health/` and `update-board-and-cdd/`.

## Story: Display Board Server Health <!-- id:st-jsn7md -->

#### Scenario: Say the cdd server is not connected <!-- id:sc-037bgz -->

*Given* the cdd server behind the session board is not connected <!-- id:st-1alffk -->
*When* the session board reads the [board](../../../space/kanban/.context/kanban-model.md#board) <!-- id:st-df6lze -->
*Then* a band across the top of the page says The cdd server is not connected <!-- id:st-2pozgx -->
*And* the header offers Update <!-- id:st-7n9tje -->

#### Scenario: Start the board's server again after an install stops it <!-- id:sc-maeejw -->

> `python scripts/install.py --restart-everything` stops every app's server so the install can replace the code it serves. A board a person started by hand had nobody to start it again, so its page stayed with no columns until someone did. The install now starts again each server it stopped, once it has installed (`Apps.stop_servers`, `StoppedAppServers.start_again` in `harness/apps/app.py`), from the code its lane's cdd server serves.

*Given* the session board is open on its server <!-- id:st-8v1ufk -->
*When* an install with --restart-everything stops the board's server <!-- id:st-6gtpj9 -->
*Then* a band across the top of the page says The session board server is not answering while the install runs <!-- id:st-o6x4mh -->
*And* the board shows its tickets again once the install is done <!-- id:st-vnova8 -->
*And* the Person can add a child to a ticket on it again <!-- id:st-9m0blr -->

#### Scenario: Show a failing tool in a toast <!-- id:sc-ua9w1s -->

> A session.json that does not read no longer fails `board.show` (Display Board's scenario Show the other tickets when one ticket's session file does not read), so the failing tool here is a child ticket whose title makes the name of a ticket already there, which `ticket.add_child` refuses.

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card)s checkout-flow and billing-report are on the [board](../../../space/kanban/.context/kanban-model.md#board) <!-- id:st-70it3h -->
*When* the Person adds a child titled Billing report to checkout-flow <!-- id:st-rdb1ph -->
*Then* a toast says cdd ticket.add_child failed: TicketNameTakenError: a ticket named billing-report already exists; give 'Billing report' another title <!-- id:st-k5ass8 -->
*But* no band says the cdd server is lost <!-- id:st-7sa9fv -->

#### Scenario: Show a server failure on one line <!-- id:sc-x547kr -->

*Given* the cdd server answers with a Python traceback <!-- id:st-ru4dpx -->
*When* the session board draws its server band <!-- id:st-fuibr5 -->
*Then* the band shows the traceback's exception line <!-- id:st-zqlihy -->
*And* the whole traceback is behind Details <!-- id:st-fjgifb -->

#### Scenario: Say a slow call is still running <!-- id:sc-80g0ln -->

*Given* the cdd server is busy <!-- id:st-4ldpwq -->
*When* a ticket call has run for eight seconds <!-- id:st-iv8ped -->
*Then* a toast says the board is still waiting on it <!-- id:st-tdystv -->

## Story: Update Board And CDD <!-- id:st-w9onzd -->

#### Scenario: Install the board again <!-- id:sc-uguqmg -->

*Given* the board is open <!-- id:st-264z23 -->
*When* the Person presses Update <!-- id:st-vsm5hq -->
*Then* the Kanban app is installed again through App.install, which installs its packages and rebuilds its page <!-- id:st-9c4ors -->
*And* the page loads again from the new build <!-- id:st-yv9d9b -->

#### Scenario: Say why the board's install failed <!-- id:sc-i7mufv -->

*Given* npm cannot install the Kanban app <!-- id:st-vvy1ie -->
*When* the Person presses Update <!-- id:st-gvicf1 -->
*Then* a toast says the Kanban install failed, with the reason and the fix <!-- id:st-8opkef -->
*And* the page keeps running as it was <!-- id:st-c2n8w8 -->
