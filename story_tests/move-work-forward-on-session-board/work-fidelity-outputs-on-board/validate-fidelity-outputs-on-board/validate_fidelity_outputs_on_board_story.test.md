---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Validate Fidelity Outputs On Board <!-- id:ep-85r2zj -->

## Story: Validate Fidelity <!-- id:st-uspxr3 -->

#### Scenario: Send the fidelity to validate <!-- id:sc-mbzhg6 -->

*Given* billing-report is the active [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) and a chat is connected <!-- id:st-j7cw58 -->
*And* its story map .context/story-map.md is there <!-- id:st-8oluhk -->
*When* the Person validates story_map <!-- id:st-p25xmx -->
*Then* the chat receives the command /actions-validate stories-story-map <!-- id:st-cqrkev -->
*And* Claude Code goes on to Save Validation Report for stories-story-map <!-- id:st-1ogjba -->

#### Scenario: Count Validate done only with no graph-rule violations <!-- id:sc-ujdy7t -->

*Given* pet-visits' story map is generated <!-- id:st-ptvulz -->
*When* Claude Code validates the story map and finds no graph-rule violation <!-- id:st-jwzzfa -->
*Then* the session log ends with validate Stories story_map <!-- id:st-0lswks -->
*And* the story_map tile marks Validate ✓ <!-- id:st-qy22nl -->
*When* Claude Code validates it again and finds actor-named-in-step on map.md line 12 <!-- id:st-bbbnor -->
*Then* the session log ends with validate Stories story_map graph-rule actor-named-in-step map.md:12 <!-- id:st-y3oiw5 -->
*And* the story_map tile marks Validate as violations again <!-- id:st-zuxdxx -->

#### Scenario: Keep Validate off with nothing to check <!-- id:sc-obl8pb -->

*Given* billing-report's story map has no file <!-- id:st-7wi7lr -->
*But* nothing is recorded on it <!-- id:st-jcfyuf -->
*When* the session board draws the story_map bar <!-- id:st-tpcal9 -->
*Then* validate is off <!-- id:st-ucp5ou -->

#### Scenario: Allow Validate again on the same output <!-- id:sc-sivgi8 -->

*Given* checkout-flow's story map has violations <!-- id:st-nim1wk -->
*When* the session board reads checkout-flow <!-- id:st-a0w0f4 -->
*Then* validate is on for story_map <!-- id:st-mhnwot -->

## Story: Save Validation Report <!-- id:st-jdzczx -->

#### Scenario: Save the report and the graph it checked <!-- id:sc-sbau7x -->

*Given* the [session](../../../../space/kanban/.context/kanban-model.md#session) checkout-flow has an entity root with a private-method-naming violation <!-- id:st-xff5lq -->
*When* Claude Code validates ddd-tactics on that file <!-- id:st-dx0i4s -->
*Then* the validation report is saved as validation-reports/ddd-tactics-20261101T100000.md naming private-method-naming <!-- id:st-oh20j1 -->
*And* the graph it checked is saved beside it as ddd-tactics-20261101T100000.json, with the rule hits on its nodes <!-- id:st-rkum3s -->
*And* Claude Code's reply says where the report is saved <!-- id:st-7my5uf -->

#### Scenario: Save one report for each listed guidance <!-- id:sc-xr6jdg -->

*Given* the session checkout-flow has edited files for ddd-tactics and stories-scenarios <!-- id:st-b6qnh4 -->
*When* Claude Code validates ddd-tactics and stories-scenarios together <!-- id:st-yu5b6c -->
*Then* validation-reports holds one stories-scenarios report and one ddd-tactics report <!-- id:st-5oc5x1 -->

#### Scenario: Leave an earlier report's graph as it was <!-- id:sc-4cltbl -->

*Given* validation-reports holds ddd-tactics-20200101T000000.json <!-- id:st-m2dhg5 -->
*When* Claude Code validates ddd-tactics again <!-- id:st-6ol8p0 -->
*Then* ddd-tactics-20200101T000000.json is unchanged <!-- id:st-j8n6i3 -->

## Story: Display Violations Band <!-- id:st-udj91m -->

#### Scenario: Show the active ticket's violations in a band <!-- id:sc-tcdlzd -->

*Given* checkout-flow is the active [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) with violations on stories-story-map <!-- id:st-6l7a7x -->
*When* the session board reads the board <!-- id:st-0o1iuc -->
*Then* a band across the page top names checkout-flow's violations <!-- id:st-hdmnjg -->

#### Scenario: Show no band when the active ticket is clean <!-- id:sc-ozzw09 -->

*Given* billing-report is the active [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) with no violations <!-- id:st-7ld0ai -->
*When* the session board reads the board <!-- id:st-nc12pw -->
*Then* no violations band shows <!-- id:st-nc2175 -->
