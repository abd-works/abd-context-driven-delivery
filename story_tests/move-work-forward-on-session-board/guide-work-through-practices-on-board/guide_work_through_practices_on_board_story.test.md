---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Guide Work Through Practices On Board <!-- id:ep-4ookh7 -->

## Story: Display Fidelity Progress <!-- id:st-vk5yhd -->

#### Scenario: Show Generate done <!-- id:sc-u0f2cj -->

*Given* pet-visits' [session log](../../../space/kanban/.context/kanban-model.md#session) has generate /work, /work/docs stories story_map markdown stories <!-- id:st-2452u4 -->
*When* the session board reads pet-visits <!-- id:st-o9mrq9 -->
*Then* the story_map tile marks Generate ✓ and Validate ○ <!-- id:st-d52s1u -->

#### Scenario: Show violations held on Validate <!-- id:sc-rvibc9 -->

*Given* pet-visits' story_map is generated <!-- id:st-l2f0ld -->
*And* its latest validate line is validate Stories story_map graph-rule actor-named-in-step map.md:12 <!-- id:st-egmeup -->
*When* the session board reads pet-visits <!-- id:st-141bg8 -->
*Then* the story_map tile marks Validate as violations and its segment shows in the violations colour <!-- id:st-ntjkvj -->

#### Scenario: Show Validate done after a clean validate <!-- id:sc-ek81rv -->

*Given* pet-visits' story_map is generated <!-- id:st-ekay0q -->
*And* its latest validate line is validate Stories story_map with no graph-rule <!-- id:st-h37x8i -->
*When* the session board reads pet-visits <!-- id:st-dt2qjj -->
*Then* the story_map tile marks Generate ✓ and Validate ✓, and the fidelity is done <!-- id:st-tme4wy -->

#### Scenario: Complete a stage's work <!-- id:sc-9ni3q7 -->

*Given* pet-visits has every Discovery fidelity generated and validated with no violations <!-- id:st-mbff37 -->
*When* the session board reads pet-visits <!-- id:st-4yq4tl -->
*Then* pet-visits waits in Discovery's Done <!-- id:st-zmcr0x -->
*And* it has no next step <!-- id:st-g3bl51 -->

#### Scenario: Show each fidelity of the stage on the ticket <!-- id:sc-h54vob -->

*Given* billing-report has nothing recorded in its [session log](../../../space/kanban/.context/kanban-model.md#session) <!-- id:st-clj3z1 -->
*When* the session board reads billing-report <!-- id:st-erahkg -->
*Then* each Discovery tile marks Generate and Validate ○, its segment dim <!-- id:st-o2u06x -->

## Story: Open Practice Tile <!-- id:st-5xs6bh -->

#### Scenario: Open a tile on a short hover <!-- id:sc-c6c473 -->

*Given* billing-report's card is expanded <!-- id:st-tb87rl -->
*When* the Person rests the pointer on the story_map tile for half a second <!-- id:st-zfwakj -->
*Then* the story_map tile's action bar opens above the grid, at full width <!-- id:st-akz59l -->
*When* the Person moves the pointer away <!-- id:st-pwsn9m -->
*Then* the action bar closes <!-- id:st-akn3vi -->

#### Scenario: Keep a pressed tile open <!-- id:sc-yocezm -->

*Given* billing-report is selected <!-- id:st-60m4xl -->
*When* the Person presses the story_map tile <!-- id:st-0fd10r -->
*Then* the story_map action bar stays open after the pointer leaves <!-- id:st-sr6y3l -->
*When* the Person presses the story_map tile again <!-- id:st-71r5rn -->
*Then* the story_map action bar closes <!-- id:st-vhw6cr -->

#### Scenario: Keep two pressed tiles open at once <!-- id:sc-lfj939 -->

*Given* billing-report's story_map tile is pressed open <!-- id:st-8z89jj -->
*When* the Person presses the bounded_context tile <!-- id:st-467lg4 -->
*Then* both action bars are open <!-- id:st-trmq52 -->
*When* the Person chooses sketch on the bounded_context bar <!-- id:st-02qupd -->
*Then* only the bounded_context bar's action is sketch <!-- id:st-ka3j5p -->

#### Scenario: Open a hovered tile beside a pressed one <!-- id:sc-9a4tl8 -->

*Given* billing-report's card is expanded with the story_map tile pressed open <!-- id:st-6ekjd2 -->
*When* the Person hovers on the ia tile <!-- id:st-014cuf -->
*Then* the ia bar opens beside the story_map bar <!-- id:st-rqtklj -->
*When* the Person moves the pointer away from the ia tile <!-- id:st-ajcnga -->
*Then* the ia bar closes and the story_map bar stays open <!-- id:st-1mj6rt -->

#### Scenario: Leave a tile in the details closed under a resting pointer <!-- id:sc-6aoc8u -->

*Given* billing-report is shown in the details <!-- id:st-a4f1f6 -->
*When* the Person rests the pointer on the story_map tile in the details <!-- id:st-h55ttj -->
*Then* the story_map action bar stays closed <!-- id:st-bswnm5 -->

## Story: Choose Ticket Practices <!-- id:st-d2ge8h -->

#### Scenario: Turn a practice off for a ticket <!-- id:sc-e1bcc4 -->

*Given* checkout-flow is the active [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) working on every [practice](../../../space/kanban/.context/kanban-model.md#practiceguidance) <!-- id:st-aujwqj -->
*And* its bounded_context tile is open <!-- id:st-f0yhpf -->
*When* the Person turns DDD off for checkout-flow <!-- id:st-79ir1c -->
*Then* a toast says DDD off for Checkout flow · saved to .sessions/checkout-flow/session.json <!-- id:st-3is43f -->
*And* the bounded_context tile closes and fades <!-- id:st-bwfm4m -->
*And* the card shows no DDD segment <!-- id:st-5hw32k -->

#### Scenario: Finish a stage on the practices left on <!-- id:sc-s7qy6m -->

*Given* pet-visits has generated and validated the story_map [fidelity](../../../space/kanban/.context/kanban-model.md#fidelityguidance) <!-- id:st-2e8ihy -->
*And* every practice but Stories is turned off for pet-visits <!-- id:st-njcps8 -->
*When* the session board reads pet-visits <!-- id:st-z2fdm3 -->
*Then* pet-visits shows in Discovery's Done <!-- id:st-olulp3 -->

#### Scenario: Keep practice switches off on a locked ticket <!-- id:sc-nvgypv -->

*Given* Active session only is on <!-- id:st-emw9gk -->
*And* billing-report is not the active [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) <!-- id:st-isonwa -->
*When* the session board draws billing-report's practices <!-- id:st-eqeh2h -->
*Then* each practice switch is off until Active session only is turned off <!-- id:st-c2v1db -->

## Story: Send Next Fidelity Action <!-- id:st-13qy4e -->

#### Scenario: Generate the next fidelity in its default format <!-- id:sc-1zidiw -->

*Given* billing-report is the active [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) with nothing recorded and a chat is connected <!-- id:st-qpmvl6 -->
*When* the Person runs billing-report's next step <!-- id:st-larkvt -->
*Then* Run next read Run next: generate before it ran <!-- id:st-kebzzw -->
*And* the chat receives the command /actions-generate stories-story-map <!-- id:st-zlelr2 -->

#### Scenario: Fill the prompt to validate <!-- id:sc-34udfy -->

*Given* back-to-backlog is the active [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) with its story map generated and a chat is connected <!-- id:st-cvb4za -->
*When* the Person runs back-to-backlog's next step <!-- id:st-mpznag -->
*Then* the chat's prompt holds /actions-validate stories-story-map <!-- id:st-uyyiyh -->

#### Scenario: Open the report while violations hold the ticket <!-- id:sc-wtqluv -->

*Given* checkout-flow's story map has a verb-noun-format violation on .context/story-map.md line 6 <!-- id:st-vrznmh -->
*But* no chat is connected <!-- id:st-spk2uc -->
*When* the Person runs checkout-flow's next step <!-- id:st-qmg7wk -->
*Then* Run next read Run next: validate <!-- id:st-jvwf01 -->
*And* the report panel opens on stories-story-map <!-- id:st-bzcj8g -->

#### Scenario: Go back to an earlier stage's fidelity still to validate <!-- id:sc-k914tb -->

*Given* pet-visits' story map is generated <!-- id:st-poydvf -->
*And* a person has moved pet-visits into Specification <!-- id:st-tz2onb -->
*When* the session board reads pet-visits <!-- id:st-taloih -->
*Then* Run next reads Run next: validate on stories-story-map <!-- id:st-k8pe7x -->

#### Scenario: Keep Run next off where it cannot run <!-- id:sc-wc5jwb -->

*Given* billing-report is the active [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) with generate next <!-- id:st-m03rfk -->
*But* no chat is connected <!-- id:st-vsmgio -->
*When* the session board draws billing-report's Run next <!-- id:st-zewfex -->
*Then* Run next is off <!-- id:st-cvzs31 -->

#### Scenario: Name nothing to run on a ticket done in its stage <!-- id:sc-3xsta3 -->

*Given* every Discovery fidelity of pet-visits is validated with no violations <!-- id:st-nzjq1z -->
*When* the session board reads pet-visits <!-- id:st-7y1ifn -->
*Then* Run next says Nothing to run next <!-- id:st-mlq3q1 -->

## Story: Send Action To Stage Practices <!-- id:st-wvoyaj -->

#### Scenario: Sketch every fidelity of a stage in one command <!-- id:sc-hbtl1l -->

*Given* billing-report is the active [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) in Discovery and a chat is connected <!-- id:st-w86e49 -->
*And* the Discovery stage head's action bar is open <!-- id:st-rzv5di -->
*When* the Person runs sketch from the Discovery stage head <!-- id:st-pzoak1 -->
*Then* the chat receives the command /actions-sketch stories-story-map ddd-bounded-context ux-ia clean-engineering-modules bdd-behavior <!-- id:st-3m4x6n -->

#### Scenario: Keep two stage heads open at once <!-- id:sc-4br3os -->

*Given* billing-report's Discovery stage head is pressed open <!-- id:st-fgq43b -->
*When* the Person presses the Specification stage head <!-- id:st-42q939 -->
*Then* both stage bars are open <!-- id:st-ekzq9u -->

## Story: Mark Ticket Done In Stage <!-- id:st-5jv4jb -->

#### Scenario: Mark a ticket done in its stage <!-- id:sc-xlqx0p -->

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) pet-visits is In progress in Discovery with only its story map generated <!-- id:st-1g2t0t -->
*When* the Person marks pet-visits done in Discovery <!-- id:st-gw23w0 -->
*Then* pet-visits shows in Discovery's Done <!-- id:st-64rjfv -->
*And* it has no next step <!-- id:st-uj63um -->
*And* a toast says Pet visits moved to Discovery · Done <!-- id:st-6y6eai -->

#### Scenario: Mark a ticket back in progress <!-- id:sc-apzz7m -->

*Given* the ticket ready-to-move is in Discovery's Done <!-- id:st-1ezvxa -->
*When* the Person moves ready-to-move back into Discovery's In progress <!-- id:st-m7zl53 -->
*Then* ready-to-move shows In progress in Discovery <!-- id:st-y71xhf -->

## Story: Open Help <!-- id:st-i4sjlg -->

#### Scenario: Open a fidelity's help <!-- id:sc-ihuwd4 -->

*Given* billing-report's story_map tile is shown <!-- id:st-3ku3l3 -->
*When* the Person opens help on the story_map fidelity <!-- id:st-faqnr1 -->
*Then* a side panel shows story_map's overview, guidance, and rules such as verb-noun-format <!-- id:st-glwoly -->
*And* it names the stage Discovery <!-- id:st-hgnkdp -->
*And* its Forge link opens https://forge.abdworks.net/abd-context-driven-delivery/fidelities/stories-story_map.html <!-- id:st-w4g8q7 -->

#### Scenario: Open a practice's help <!-- id:sc-4jkbm1 -->

*Given* billing-report's [practices](../../../space/kanban/.context/kanban-model.md#practiceguidance) are shown in the details <!-- id:st-8y6mlx -->
*When* the Person opens help on the Stories practice <!-- id:st-fjufr2 -->
*Then* a side panel shows Practice overview and SHARED RULES such as do-not-invent-requirements <!-- id:st-o0ehdd -->
*And* it names no fidelity <!-- id:st-q0bdtn -->
*And* its Forge link opens https://forge.abdworks.net/abd-context-driven-delivery/context-tools/stories.html <!-- id:st-s4ez5t -->

#### Scenario: Link the ddd model fidelity to its own page <!-- id:sc-9bp2vo -->

*Given* the catalog has a page for the ddd model fidelity <!-- id:st-c8jpg4 -->
*When* the Person opens help on the ddd model fidelity <!-- id:st-9b2581 -->
*Then* its Forge link opens https://forge.abdworks.net/abd-context-driven-delivery/fidelities/ddd-model.html <!-- id:st-dscqkb -->

## Story: Add Active Ticket To System Prompt <!-- id:st-kzktkr -->

#### Scenario: Name the active ticket and its next guidance in the system prompt <!-- id:sc-ijd7dp -->

> From `story_tests/move-work-forward-on-session-board/guide-work-through-practices-on-board/add-active-ticket-to-system-prompt/add_active_ticket_to_system_prompt_story.test.py`, generated 2026-11-16 from the story test's code.

*Given* checkout-flow, titled Checkout flow, is the active [ticket](../../../.context/kanban-model.md#ticket--card), in Discovery, with stories-story-map next <!-- id:st-ec7rxf -->  
*When* a chat with the cdd-board mod loaded composes its system prompt <!-- id:st-xwnuk1 -->  
*Then* the system prompt holds CDD session board: you are working on ticket checkout-flow (Checkout flow), in Discovery. Its next guidance is stories-story-map. <!-- id:st-09gzwr -->  
  *And* it says each fidelity goes through generate, then validate <!-- id:st-14nfki -->

#### Scenario: Say a done ticket waits for a person to move it <!-- id:sc-prlvr0 -->

> From `story_tests/move-work-forward-on-session-board/guide-work-through-practices-on-board/add-active-ticket-to-system-prompt/add_active_ticket_to_system_prompt_story.test.py`, generated 2026-11-16 from the story test's code.

*Given* the active [ticket](../../../.context/kanban-model.md#ticket--card) ready-to-move is in Discovery's Done with no next guidance <!-- id:st-3dhttq -->  
*When* the chat composes its system prompt <!-- id:st-p65xuq -->  
*Then* the system prompt says Its stage is done and waits for a person to move it. <!-- id:st-g4escq -->

#### Scenario: Add nothing with no active ticket <!-- id:sc-eblbzg -->

> From `story_tests/move-work-forward-on-session-board/guide-work-through-practices-on-board/add-active-ticket-to-system-prompt/add_active_ticket_to_system_prompt_story.test.py`, generated 2026-11-16 from the story test's code.

*Given* no [ticket](../../../.context/kanban-model.md#ticket--card) is active <!-- id:st-ukuc0t -->  
*When* the chat composes its system prompt <!-- id:st-ab6hot -->  
*Then* the system prompt holds no session board section <!-- id:st-8p17yu -->

## Story: Choose Session And Practice Roots <!-- id:st-vx1kyh -->

> Requested 2026-11-16 ("we need better instructions on session setup to scan for all relevant folders to set up roots correctly across product, tests, domain etc."): a session's roots cover exactly the pieces its ticket works on, in every practice it has on, and nothing beside them.

#### Scenario: Root a session on one aggregate's pieces in every practice <!-- id:sc-vzvlze -->

*Given* the ticket refund-order names the Refund aggregate, which the repository keeps in domain/orders/refund, implements in src/orders/refund, and covers in story_tests/manage-orders/refund-order <!-- id:st-7e2zky -->  
*And* domain/orders/payment, src/orders/payment and story_tests/manage-orders/place-order sit beside them <!-- id:st-nr05lv -->  
*When* the agent sets up refund-order's session roots <!-- id:st-gpgrtd -->  
*Then* DDD's model and tactics are rooted at domain/orders/refund <!-- id:st-sijrbl -->  
  *And* Clean Engineering's code is rooted at src/orders/refund <!-- id:st-esjarn -->  
  *And* Stories' scenarios and acceptance tests are rooted at story_tests/manage-orders/refund-order <!-- id:st-c0wm39 -->  
  *And* no root names domain/orders/payment, src/orders/payment or story_tests/manage-orders/place-order <!-- id:st-ruyfys -->

#### Scenario: Add a folder found later beside the roots a fidelity has <!-- id:sc-cqdvm9 -->

*Given* refund-order's acceptance tests are rooted at story_tests/manage-orders/refund-order <!-- id:st-wg2jax -->  
*When* the agent finds a story test of the Refund aggregate in story_tests/ship-orders/return-parcel <!-- id:st-bahsi9 -->  
*Then* it adds story_tests/ship-orders/return-parcel to the acceptance tests' roots with fidelity-session-output.add_root <!-- id:st-7ehya7 -->  
  *And* the acceptance tests keep story_tests/manage-orders/refund-order <!-- id:st-e4s1hv -->

#### Scenario: Propose roots from the ticket and its branch, then confirm them with the person <!-- id:sc-th9b1u -->

*Given* refund-order's ticket text names Refund <!-- id:st-ymdg1s -->  
*And* its branch changed domain/orders/refund/refund.py and story_tests/manage-orders/refund-order/refund-order.story.shared.py <!-- id:st-tyl9vg -->  
*When* the agent asks each fidelity for the roots it proposes <!-- id:st-33qthm -->  
*Then* DDD's tactics propose domain/orders/refund and Stories' acceptance tests propose story_tests/manage-orders/refund-order <!-- id:st-3vz3bo -->  
  *And* the agent shows the proposed roots for each practice and fidelity to the person <!-- id:st-ermeiz -->  
  *And* it sets them only once the person confirms them <!-- id:st-t5v0l9 -->

#### Scenario: Refuse a file or an empty path as a root <!-- id:sc-lxnt8t -->

> Exploratory testing, widget-12: a file and an empty path were kept as roots, and generate then told the agent to write there. Changed (the person, 2026-11-26): a fidelity's root may be a file, as Add to practice in the Files app adds one; the folder a practice writes its documents under must still be a folder.

*Given* refund-order's acceptance tests are rooted at story_tests/manage-orders/refund-order <!-- id:st-p4ffo8 -->
*When* the agent chooses the file domain/orders/refund/refund.py as the folder Stories writes under <!-- id:st-niuuso -->
*Then* the choice is refused, saying domain/orders/refund/refund.py is a file <!-- id:st-vozkt0 -->
*When* the agent chooses an empty path as Stories' root <!-- id:st-a0lm8h -->
*Then* the choice is refused, saying an empty path names no folder <!-- id:st-serw1w -->
  *And* the acceptance tests keep story_tests/manage-orders/refund-order <!-- id:st-bdryyv -->
