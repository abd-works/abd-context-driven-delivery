---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Generate Fidelity Outputs On Board <!-- id:ep-e0yfxs -->

## Story: Choose Action And Formats <!-- id:st-j9yk4t -->

#### Scenario: Pick the fidelity's default format <!-- id:sc-u1iuwq -->

*Given* billing-report's story_map [fidelity](../../../../space/kanban/.context/kanban-model.md#fidelityguidance) has no file generated <!-- id:st-v03y9o -->
*When* the Person opens the story_map tile <!-- id:st-s032oo -->
*Then* the generate action is chosen with the markdown chip picked <!-- id:st-plr1fy -->

#### Scenario: Keep a generated format picked <!-- id:sc-0zlemk -->

*Given* billing-report's story map is .context/story-map.md, already there <!-- id:st-r2u09q -->
*When* the Person opens the story_map tile <!-- id:st-buna21 -->
*Then* the markdown chip is green and still picked, as the session keeps its formats chosen until the Person changes them <!-- id:st-spudty -->

#### Scenario: Stand one chip for a group of formats <!-- id:sc-q9dqbv -->

*Given* billing-report's story map is generated in markdown and its bounded context is not <!-- id:st-pfcbor -->
*When* the Person opens the Discovery stage head on story_map and bounded_context <!-- id:st-ppgfao -->
*Then* the bar shows a diagram chip and a markdown chip <!-- id:st-phzvs9 -->
*And* the markdown chip reads 1 of 2 with the hint markdown: 1 of 2 done, selected <!-- id:st-5y7v9m -->

#### Scenario: Offer no chip for a fidelity output that is not a format <!-- id:sc-k192ke -->

> Requested 2026-11-16 ("make sure thin_slice and realization are NOT format options"), not walked. The story map's thin slice and the scenarios' realization are files their fidelity writes, not formats a person picks.

*Given* billing-report's story_map writes a thin slice beside its markdown, drawio and whiteboard <!-- id:st-uozkxy -->
*And* its scenarios write a realization beside their markdown, python and typescript <!-- id:st-x7oeum -->
*When* the Person opens the story_map and scenarios bars, the chat bar's format chips or the Files app's header <!-- id:st-fd1gei -->
*Then* each shows only the diagram, markdown and code chips its fidelities offer <!-- id:st-91p7u5 -->
*But* no thin_slice or realization chip, and choosing thin_slice or realization as a format is refused <!-- id:st-8zf7wq -->
*And* the thin slice and realization files still belong to story_map and scenarios <!-- id:st-2hjm5l -->

#### Scenario: Keep the last format picked <!-- id:sc-j6xwq4 -->

> Answered 2026-11-23 (exploratory testing, widget-13): a [fidelity](../../../../space/kanban/.context/kanban-model.md#fidelityguidance) keeps at least one format chosen, so generate always has a format to write in.

*Given* billing-report's story map is already in markdown <!-- id:st-m5y5w7 -->
*And* markdown is the only chip picked on the story_map bar <!-- id:st-6awjbc -->
*When* the Person unpicks the markdown chip <!-- id:st-06a0qo -->
*Then* a toast says markdown is the only format chosen for story_map <!-- id:st-udpaat -->
*And* the markdown chip stays picked <!-- id:st-v08kss -->

#### Scenario: Choose a format for a practice switched off <!-- id:sc-byac0f -->

> Answered 2026-11-25: switching a practice off changes only what the board and chat show; an action sent to the agent still works on it, so a format chosen for it is kept.

*Given* UX is switched off for billing-report's session <!-- id:st-hd6ehi -->
*When* Claude Code chooses drawio for UX's ia <!-- id:st-r370v6 -->
*Then* billing-report's session.json keeps drawio chosen for ia <!-- id:st-oe45q7 -->

## Story: Run Chosen Formats <!-- id:st-ggz5fz -->

#### Scenario: Keep Run off on a render with nothing to render <!-- id:sc-zdew5n -->

*Given* billing-report's story map has no file <!-- id:st-6104xu -->
*When* the Person chooses render on the story_map bar <!-- id:st-dqbk5e -->
*Then* Run is off <!-- id:st-o64box -->

#### Scenario: Keep Run off with no chat <!-- id:sc-wbb1on -->

*Given* the story_map bar has the markdown chip picked <!-- id:st-mzpbjf -->
*But* no chat is connected <!-- id:st-e0keqc -->
*When* the session board draws the story_map bar <!-- id:st-n2xcwh -->
*Then* Run is off <!-- id:st-yc0ecy -->

#### Scenario: Keep Run off on a locked ticket <!-- id:sc-mxy51k -->

*Given* Active session only is on <!-- id:st-kqythw -->
*And* billing-report is not the active [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) <!-- id:st-2osnq3 -->
*And* billing-report's story_map bar has the markdown chip picked <!-- id:st-trdy5h -->
*When* the session board draws billing-report's story_map bar <!-- id:st-eyku4p -->
*Then* Run is off <!-- id:st-x220gr -->

#### Scenario: Write each fidelity in its own default format from a stage Run <!-- id:sc-bmwgyw -->

*Given* checkout-flow's story map has its markdown written <!-- id:st-4nrkb6 -->
*And* its bounded context has none <!-- id:st-0trri1 -->
*When* the session board opens the Discovery stage bar <!-- id:st-wukte4 -->
*Then* the markdown chip is picked, since the bounded context has not made its default format <!-- id:st-zxfsch -->
*And* Run sends `format=markdown,python`, of which each fidelity takes the first it writes <!-- id:st-7aaa1z -->

## Story: Resolve Fidelity Output Paths <!-- id:st-j16r7o -->

#### Scenario: Put a fidelity's files under its practice's root <!-- id:sc-knovtc -->

*Given* the [session](../../../../space/kanban/.context/kanban-model.md#session) alpha works in /work <!-- id:st-9p9h7d -->
*And* the story_map fidelity declares markdown .context/story-map.md and drawio .context/story-map.drawio <!-- id:st-fomdhc -->
*When* Claude Code asks where story_map's files go <!-- id:st-dxb27e -->
*Then* the markdown file is /work/.context/story-map.md <!-- id:st-004wia -->

#### Scenario: Use the practice's root named in session.json <!-- id:sc-1j3pq9 -->

*Given* alpha's session.json names docs/stories as the stories root <!-- id:st-afhmit -->
*When* Claude Code asks where story_map's files go <!-- id:st-ylr1hv -->
*Then* the markdown file is /work/docs/stories/.context/story-map.md <!-- id:st-oq8rke -->

#### Scenario: Prefer the fidelity's own root <!-- id:sc-0ya2ev -->

*Given* alpha's session.json names docs/stories for stories and docs/map for story_map <!-- id:st-vvvnrb -->
*When* Claude Code asks where story_map's files go <!-- id:st-8a6iwm -->
*Then* the drawio file is /work/docs/map/.context/story-map.drawio <!-- id:st-sl0ydl -->

#### Scenario: Rename a single-file output and keep a pattern <!-- id:sc-tf3s09 -->

*Given* alpha's session.json names our-map.md for story_map's markdown and one-file.py for scenarios' python <!-- id:st-sygz24 -->
*When* Claude Code asks where story_map's and scenarios' files go <!-- id:st-b1efja -->
*Then* story_map's markdown is /work/.context/our-map.md and its drawio stays /work/.context/story-map.drawio <!-- id:st-wxxr5l -->
*And* scenarios' python keeps its declared name, such as archive_ticket_story.test.py for the story Archive Ticket <!-- id:st-liuebn -->

## Story: Generate Fidelity Output <!-- id:st-i4mud4 -->

#### Scenario: Send the generate command from a tile <!-- id:sc-jp7tb5 -->

*Given* billing-report is the active [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) with nothing generated and a chat is connected <!-- id:st-ebdvfj -->
*And* its story_map bar has generate chosen and the markdown chip picked <!-- id:st-q4gctd -->
*When* the Person runs generate on story_map <!-- id:st-5p2o48 -->
*Then* the chat runs /actions-generate stories-story-map format=markdown <!-- id:st-xqttcl -->
*And* the bar keeps the markdown chip picked for the next run <!-- id:st-m2k26r -->
*And* Claude Code goes on to Resolve Fidelity Output Paths for stories-story-map <!-- id:st-uwvssl -->

#### Scenario: Render the earlier fidelity into a new format first <!-- id:sc-jn3uxx -->

*Given* pet-visits' story map is docs/.context/story-map.md, generated in markdown only <!-- id:st-mwhvpw -->
*When* the Person generates scenarios in drawio <!-- id:st-e5d109 -->
*Then* the first command is /actions-render stories-story-map format=drawio source=markdown <!-- id:st-9u65qe -->
*And* the last is /actions-generate stories-scenarios format=drawio <!-- id:st-qc1cmm -->

#### Scenario: Count a generate line as Generate done <!-- id:sc-115aoi -->

*Given* the [session log](../../../../space/kanban/.context/kanban-model.md#session) of pet-visits has no generate line for story_map <!-- id:st-nw8jad -->
*When* Claude Code finishes generating the story map <!-- id:st-dyazuc -->
*Then* the session log ends with a generate line naming stories story_map markdown <!-- id:st-2ooezw -->
*And* the story_map tile marks Generate ✓ <!-- id:st-y7u6mc -->

## Story: Render Fidelity Format <!-- id:st-xl007a -->

#### Scenario: Render existing output into another format <!-- id:sc-y6r599 -->

*Given* billing-report's story map is .context/story-map.md, in markdown <!-- id:st-veggyz -->
*And* a chat is connected <!-- id:st-6zb0al -->
*When* the Person renders story_map into the diagram format <!-- id:st-3gix60 -->
*Then* the chat receives the command /actions-render stories-story-map format=drawio,whiteboard <!-- id:st-cac6pc -->

#### Scenario: Keep render off with nothing to render <!-- id:sc-jach8e -->

*Given* billing-report's story map has no file <!-- id:st-of5hg7 -->
*When* the Person chooses render on the story_map bar <!-- id:st-4nqjul -->
*Then* Run is off <!-- id:st-vhpojq -->

## Story: Send Tile Action To Chat <!-- id:st-4s5ra2 -->

#### Scenario: Send sketch, iterate, or document as its own command <!-- id:sc-7kbbsq -->

*Given* billing-report is the active [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) and a chat is connected <!-- id:st-lp27iu -->
*And* its story_map bar is open <!-- id:st-k5wzbd -->
*When* the Person runs sketch on story_map <!-- id:st-zue6qw -->
*Then* the chat receives the command /actions-sketch stories-story-map <!-- id:st-1c7yx0 -->
*When* the Person runs iterate on story_map <!-- id:st-vbudlp -->
*Then* the chat receives the command /actions-iterate stories-story-map <!-- id:st-iwmcai -->
*When* the Person runs document on story_map <!-- id:st-be9wmw -->
*Then* the chat receives the command /actions-document stories-story-map <!-- id:st-e16lzs -->

#### Scenario: Tell the person which chat got the command <!-- id:sc-492bqp -->

*Given* two chats are connected and none is picked <!-- id:st-mn8hc7 -->
*When* the Person runs sketch on story_map <!-- id:st-w831h2 -->
*Then* nothing is sent <!-- id:st-zywfo5 -->
*When* the Person picks a chat and runs sketch again <!-- id:st-bliryk -->
*Then* a toast says Sent to the chat: /actions-sketch stories-story-map <!-- id:st-n3bon4 -->
