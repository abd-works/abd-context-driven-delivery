# Design canvas issues: root causes and themes

Written 2026-12-11 by robot Analyst for the lead to show the person, and corrected the same day after a review. It covers every problem to date with the UX design canvas and the tools around it, read from: the comments on the canvas, the fix cards taken off the queue with the person's sent-back answers, the GitHub issues, the debug reports, every `corrections.log`, the session's error file, the cdd server's log, the Saving chat's list of errors in flight, and the lead's notes.

Each issue appears once, under the theme that explains it, and was checked against every commit since it was reported. Each issue ends with its status:

- **Fixed** names the commit that fixed it.
- **Redrawn, not published** means the prototype was changed but the person has not yet seen it on a published canvas.
- **Open** means nothing has changed it.

**Times are UTC.** The sources mix clocks, so each one was converted:

- The session's error file and the server log's own lines are in UTC.
- Some server-log lines (the launcher's), the two debug reports named `20261210T23…`, and the Saving chat's "20:39:05" are local time (UTC−5).
- Commit times are converted from UTC−5.

The cdd server serves this checkout from disk, so a commit takes effect at the next server start. The server started at 01:53Z (pid 44932) and 03:01Z (pid 54636). Pid 2952 died at 05:07:06Z, and the restart after it (pid 12252) served everything up to 9abc3e108.

File references are from the repository root. The file ends with why validate missed each theme and the fix plan for the UX mockup tools, which comes before the canvas is redone.

## The themes at a glance

| # | Theme | Root cause | Issues | Fix at its source |
|---|---|---|---|---|
| 1 | The UX guidance has two definitions of a screen | `ux.md`'s rules say a screen is one combination of views. The procedural files generate hands every agent beside it (`guidance/shared.md`, `ia.md`, `mockup.md`), and `ux.md`'s folder tree and fidelity table, define a screen again, as a user goal, one HTML per goal, a tab its own screen | 6 | Take the screen definition out of the procedural files and point them at `ux.md`'s rules, so one definition exists; bring `ux.md:16` and `:45` to it; a graph rule for `screen-is-a-combination-of-views` |
| 2 | The checks reward words on the screen, not a working screen | `every-scenario-has-a-state` passes when the prototype's text holds the scenario's name; the walk looks for the steps' values as text and renders each screen alone, not through the canvas | 2 | Check, by the pair's path, that each user-facing pair has an interaction whose action changes the session state; walk the real canvas in a browser |
| 3 | Mockups are drawn from scratch instead of from the running app | The canvas guidance calls writing markup "from scratch" the main path; reading the existing app is a Scope question, never a step; nothing checks that a pane the product has is drawn from its code | 15 | Porting the product's own view is the only path when the view exists; a step that opens the running app and lists each view with its source; `screen-files-from-production` a violation when a production view exists and a prototype is drawn |
| 4 | The story explorer's step groups mix two groupings | `_grouped` ends a group where an interaction's pair ends on one screen, and also where an action ends for any other screen that shows the story but carries none of its pairs; a group's state is read from its When as well as its Thens | 6 | One grouping from the scenario's own steps for every screen; a group's state is its pair's, none for the Givens; empty epics left out in the render |
| 5 | Pairs go stale after step edits, and interactions are found by name | Stories tools that add, remove or reword a step do not re-pair the interactions that link it; screen tools find an interaction by its name, which is the When's words. The read no longer stops on a broken pair (fixed in b4e2136a8) | 7 | Stories step tools re-pair the interactions of the scenario they change; find interactions by path and give them names that do not collide; a rule that every scenario of a shown story reaches a screen |
| 6 | The format writers cannot write some node kinds | Each format writes a node's own lines only for the node kinds someone wrote a writer for; a missing one queues the edit, and every later edit to that file waits behind it. Formats that leave a fact out pass it since 31c956233, but html declares nothing it leaves out | 13 | html lists the facts it leaves out and writes a new screen; the json writer handles an empty list followed by another key; a spec of every node tool over every format and node kind |
| 7 | UX map edits and graph builds are slow and fragile | Each new screen, region or control writes all held edits, reads the whole 4,820-line `ux.json` again and places every node of the map again; each changed-file check rebuilds the whole graph (#187); two server deaths with no cause logged; a module imported after a change runs beside classes loaded before it | 11 | Place only the new record and keep a batch's writes held; re-read only the changed file (#187); log why the server exits; load every practice module at server start |
| 8 | Reviews reached the person before the change was on the canvas | Robots wrote review steps naming versions not yet rendered or published; a canvas version does not record which sources it was rendered from | 4 | Record on each version the sources and times it was drawn from; render and publish answer "stale" when a source changed after |
| 9 | Scenario rules and content | Scenario rules conflict with the person's Examples rule; scenarios written without the app's context or the reader in mind | 11 | Change `outline-requires-many-permutations`; one form for Examples; judged checks for a Then a reader cannot place and an example with no context |
| 10 | The brand is not recorded where the render reads it | The brand opt-in lives only in the session's robot brief, not in the UX map's theme | 1 | Record the brand on `ux.json`'s theme; a rule that the prototype's colours come from the theme's tokens |
| 11 | New requirements the person gave as comments | Not defects: behaviour the person asked for on the canvas | 7 | Written into scenarios already; keep them in the batch of checks |

83 issues in all. Themes 1 to 5, 8 and 10 are the UX mockup tooling and guidance; themes 6 and 7 are the shared graph writers and the server under it; theme 9 is the Stories practice.

---

## 1. The UX guidance has two definitions of a screen

`ux.md`'s rules were changed to the person's corrections: `screen-is-a-combination-of-views`, `story-is-a-user-goal` and `build-as-the-app-is-built` (`cdd_guidance/practices/ux/ux.md:57-59`, commit 3faac5229, 04:51Z), with `ux.md:123` and `model/schema.yaml:56` in line. But the procedural files that generate hands every agent beside it define a screen a second time, the old way, so agents follow whichever definition they read last. The cause is the second definition, not its words: any procedural file that defines a screen can drift from the rule again.

- **The UX map split the guidance page into a screen for each story and step.** The person: "a screen is not a page, it is a unique combination of views". Cause: `guidance/shared.md:5` ("A screen is a coherent user goal"), `guidance/ia.md:7` ("each distinct user goal gets a screen"), `guidance/mockup.md:13` ("One HTML per user goal"), `ux.md:16` (the folder tree's `<user-goal>.html`) and `ux.md:45` (the fidelity table's "one HTML per concrete user goal"). Open.
- **Copies of one page drifted apart.** On Create Session the person saw "data on screen not the same". Cause: each story's copy of the guidance page was drawn on its own. The prototype is now one page put together from its views (f9f08eb5d, 05:02Z): redrawn, not published. The guidance cause is open.
- **Tabs and states were still split into screens.** Cause: `guidance/shared.md:11` ("Tab states are separate screens"), `guidance/ia.md:17` ("Different tab contents = different screens") and `guidance/ia.md:19` ("Different user types seeing different things = different screens"), which teaches the same old model. Open.
- **The UX map had to be folded by hand, then generated again, then paused mid-way.** Cause: the generate pass read the old procedural definition and the new rule together. `ux.md:123`, the Scaffold line, was brought in line by 3faac5229; the procedural files are open.
- **Scribe reported that the mockup guidance still says a screen is a user goal and that tab states are separate screens** (an interruption on the themes card). True of `guidance/shared.md:5` and `:11`; `model/schema.yaml` was already brought in line on 2026-12-10. Open.
- **Two scenarios fit no screen**: the outline "A following pane shows what the parent selected" shows a different pair of panes in each of its eight examples, and "A pane remembers the nodes open in it" shows the Knowledge Graph app with the File Explorer, a set of views no screen has. Cause: `screen-is-a-combination-of-views` does not say what to do when one outline's examples change the set of views. Open.

**Fix at the source:** take the definition of a screen out of `guidance/shared.md`, `guidance/ia.md` and `guidance/mockup.md`, and have each point at `ux.md`'s rules instead, keeping only how to work (steps, layout patterns, control types). Change `ux.md:16` and `:45` to one page per combination of views. Add to `screen-is-a-combination-of-views` what an outline whose examples change the views does: each example's interaction sits on the screen of its own set of views, and a set no screen has gets a screen. Add a graph rule for `screen-is-a-combination-of-views` that reports two screens holding the same set of regions.

## 2. The checks reward words on the screen, not a working screen

- **The step sentences were written into the panes as the state.** The person: "why would you put the scenario text into the prototype but not actually update the prototype screen" (`harness/.context/ux/corrections.log`, 2026-12-10). Cause: `every-scenario-has-a-state` passes when the prototype's source text contains the scenario's name (`cdd_guidance/practices/ux/rules/canvas_rules.py:92`, through `ScreenArtboard.names`, `model/claude_design/screen_artboard.py:93-95`), and the walk looks for the values each step names as text on the screen (`model/claude_design/screen_walk.py:1-12`). Writing the sentence into a pane is the cheapest way to pass both, and it joins a scenario to its state by its name, which the graph identity rule forbids. The prototype now builds each state from session actions (fee24338a 05:06Z, 7884bbaeb 05:17Z): redrawn, not published. The check is open.
- **On the published canvas, picking a scenario changed nothing**: "not a single one of these looks done" and "the stories do nothing on click". Cause: the walk renders each screen alone in Node with the props it would get (`screen_render.cjs`, `screen_walk.py`), never through the canvas's own explorer in a browser, so a canvas whose explorer does not hand the scenario to its screen still passes. The canvas now opens in play mode (2268bd996, 04:37Z) and hands each screen its scenario and states (f41a69477, 05:09Z), both served after the 05:07Z restart and not yet rendered and published. The walk is open.

**Fix at the source:** keep what the rebuild started (each step's state is the scenario's Givens with each earlier action applied) as the render's contract. Replace the name check with one that each user-facing pair's action exists in the prototype's action list, found by the pair's path, and changes the session state. Walk the real canvas in a browser, picking each scenario in its explorer, and report a pane drawn twice or a screen that did not change.

## 3. Mockups are drawn from scratch instead of from the running app

Most of the person's angriest comments are here. The guidance tells the agent to write screens from scratch first: `model/claude_design/story_canvas.md:60` (`written-from-scratch`, "The main path"), and `ux.md:215` ("Write the markup from scratch, or take it from an existing app"). Reading what exists is only a Scope question (`ux.md:175-177`), and the Stories rules `do-not-invent-requirements` and `explore-full-interaction-surface` (`cdd_guidance/practices/stories/stories.md:26`, `:192`) are prose nobody checks. `screen-files-from-production` (`ux.md:248`) treats a prototype as "a production view not built yet", so it never reports a prototype drawn where the product already has the view.

Many symptoms have been redrawn in the prototype since they were reported, but none is on a published canvas yet, and the guidance that caused them is open for all of them.

- **A commit viewer and a commits pane were invented.** "we don't have a commit viewer", "WE DONT HAVE A COMMIT SCREEN", "you keep inventing [things] I'm not asking for; want to see a git change, go to git" (three comments; the pane was in 19 scenes). The prototype no longer has a commit viewer: redrawn, not published.
- **Scenarios tested git, not CDD.** "we aren't testing git, this is not a scenario": scenarios whose When was a git revert or an agent asking git. Open.
- **A Changes button was invented** over the Files app's existing stage filter with counts: "is existing filter for stages and counts!!! don't change it". Open.
- **A create-session dialog was invented.** "where are we opening the create session dialog like we do in the kanban board", "please check Kanban Board for this under start ticket", and the most important existing behaviour, setting the session root and practice roots, was missing. Open.
- **The failure display was invented** as a message beside the panes: "where is this on the screen?", "the message doesn't appear until you open the error widget", "no; it's just supposed to be the icon, no text, clicking shows the failure dashboard", "you just don't get it, look at the current chat UI, there is an icon with no text except in its tooltip, it pulses and changes colour" (sent back twice), and "a failure icon in the top right corner (same behaviour as the chat UI)". The icon is now drawn as the chat bar draws it (a2b508d80, 04:39Z) and opens the failure dashboard (5ea086417, 04:51Z): redrawn, not published.
- **The File Explorer was drawn with names, tags and labels** the Files app does not have: "you are in a file explorer, you show files not names and tags", "you are literally modelling the same behaviour as the current file explorer", "why are you inventing these weird displays, LOOK AT THE CURRENT APP", "will you look at the current APP", and the Content Viewer "doesn't match" the file viewer. The File Explorer is now the Files app's folder tree (88fcda286, 00:36Z): redrawn, not published. It is still a drawing of the tree, not the Files app's own view mounted.
- **Graph nodes carried kind words** instead of the Knowledge Graph app's icons: "use icons, not an entire word". Redrawn with the Graph app's kind marks (88fcda286): not published.
- **The Knowledge Graph was drawn as a view of the File Explorer.** "there isn't such a thing, we are refactoring the knowledge graph to be independent of the file viewer". The prototype now has its own Knowledge Graph view (f9f08eb5d): redrawn, not published.
- **The chat bar said "server healthy"** where the person wants the word CDD in its status colour with a sentence on hover. The scenario Givens in `GuidancePage.dc.html:256` still set the health text "server healthy". Open.
- **The person was asked which colour a changed story takes**: "I don't know what's being asked here". The answer was in the Files app's code. Open (a question asked instead of read from code).
- **Eleven Whens left the screen as it was**, found while the guidance page was rebuilt from session actions. Cause: hand-drawn scenes for a When copied its Given's scene with a word changed, instead of the page being built from its views as the app is. Each step is now a session action (7884bbaeb, 05:17Z): redrawn, not published.
- **Two scenes drew one pane twice.** Cause: scenes drawn by hand for each step, not one component per view. Fixed in the same commit: redrawn, not published.
- **Validate found 32 screen positions holding action names** such as `sub-arrange-panes` (`positions-hold-no-data`). Cause: hand scenes chosen by an action name typed into each screen's positions. The hand scenes are gone (7884bbaeb), but `ux.json` still holds 13 `sub-…` names. Open, for the canvas rebuild.
- **"the tree you have should look a lot more like the story explorer we are using".** Cause: the prototype redraws a tree the canvas already draws. Restyled after the explorer (88fcda286): redrawn, not published.
- **Ten look problems remained after the restyle**: shadows, the parent pane in orange, a 4-pixel selection bar against the explorer's 10, depth as margin so shading moved right, other indents and a practice dot, every scenario in semibold, changed nodes in orange instead of the change colour, a blue that is no brand colour, light-theme stickies on the dark page, and greys outside the brand's tokens. Cause: each was a redrawing of something the product or the canvas's explorer already draws. On Mockup's card 861e8c31fdec. Open.

**Fix at the source:** in `story_canvas.md` and `ux.md` step 10, make porting the product's own view the only path when the product has it, and writing from scratch only for a view nobody has built. Turn the mockup Scope question into a step: open the running app (`app.open`), list each existing view the screen shows with its source file, and port those. Make `screen-files-from-production` a violation when the UX map names a production view for a pane and the screen draws a prototype instead. Add the same step to the Stories scenarios fidelity for carried-over behaviour ("read from code, ask only about new behaviour", as the robot brief already says).

## 4. The story explorer's step groups mix two groupings

`_grouped` (`cdd_guidance/practices/ux/model/claude_design/story_canvas.py:463-483`) ends a group on a step where two different things happen:

- an interaction's pair ends on that step, on a screen that carries the scenario's pairs (`pair_ends_on`);
- an action ends on that step (`_action_ends`, `:718-727`), for any other screen that shows the scenario or its story but carries none of its pairs (`_screens_naming_no_steps`).

When a scenario has no pairs, only the action ends apply. When it has pairs and another screen also shows the story, both sets of ends apply at once, and the groups no longer match the scenario's pairs.

- **Each action ran twice and the Givens showed the first When's result** (Mockup's report on version 5, rendered after the 05:07Z restart). For "Show a pane's app starting, then running" (two pairs: step 2 with step 3, step 4 with step 5) the screen's states came out as starting, starting, running, running. The cause is the mixed grouping, not `_filled`. The Knowledge Graph node editor screen carries both pairs, and another screen shows the story, so the groups end on step 2 (an action end), step 3 (a pair end), step 4 (an action end) and step 5 (both). That makes four groups for two pairs. `_state_of_group` (`project_story_canvas.py:602-608`) then takes a group's state from its last step that keeps one, and `ShownPlaces.state_at` (`model/shown_places.py:76-90`) answers the pair's state for its When as well as its Thens. So the group ending on the first When, which holds the Givens, gets "starting", and each pair's state appears twice. `stepGroupStates` is built from `states_of_scenarios` without `_filled`, and `statesShown` (`story_screen.py:196-203`) applies every state up to the line chosen, so each act runs twice. This is also where the walk's "screen stays as it was" lines for Toggle Pane and the failure stories come from. Open.
- **Each When→Then pair did not get its own line in the explorer**; it was patched by hand after every render. The explorer now gives each step its own line, its And and But set in under it, and every line of a pair picks that pair's state (5dab4ef51, 00:01Z; `story_canvas.md`, eb65d5e06). Fixed, but the session's robot brief asks for one line per pair: the lead should say which one stands.
- **A Background showed as four Givens one after another**, repeated under each story, with its Ands dropped: "why are there 4 givens in a row? repeating the same lines, what a mess". A Background is now a node of its own at `<story>/background` (6a9c640c3, 01:04Z), but the render still groups a Background through the same `_grouped`. Open until the canvas is rendered again.
- **An empty sub-epic showed in the explorer**: "no sub epics or stories in here?". It is held off by a script run after each render, not by the render. Open.
- **The screen did not match the explorer line chosen**: "your screen is not lined up to the iteration". Same cause as the first bullet. Open.
- **Steps with no pair had no line and no state**: "no interactions!", "interactions not in the screen", "no interactivity with UX". Lines: fixed by 5dab4ef51. States: open, as a scenario whose pairs no interaction carries still reaches no state.

**Fix at the source:** make the scenario's own grouping the only one, for every screen, never ending a group by which screen carries a pair. `_action_ends` is that grouping, but it ends a group on the When before each run of Thens. Used alone, it would give the Givens group the first When's state and each Then group the next When's. So the group should end on the last Then that answers each When: the Givens alone first, then each When with its Thens. A group's state is its pair's state and none for the Givens. Leave empty epics out in the render itself and drop the after-render script.

## 5. Pairs go stale after step edits, and interactions are found by name

- **Adding one Then to a scenario stopped every tool.** After a tooltip line was added to Show Failure Icon In Status Row, the graph build failed with `NoStepPair` (session error file: 23:21Z on 12-10, then 00:26Z, 00:31Z, 00:34Z and 00:36Z), and the render, `screen.set_interaction_pair` and `scenario.new_step` failed until it was mended. All five failures came from the read (`_InteractionPairLinks._link_pair`), before b4e2136a8 (00:39Z) made the read keep a broken pair on its interaction as `step_pair_broken`, which `interaction-carries-a-whole-pair` reports. Fixed. The three later refusals (00:44Z, 00:45Z, 01:03Z) came from `pair_checked` refusing `screen.set_interaction_pair` calls whose pairs left out the new tooltip Then ("a pair names every Then of its When"). That check is correct; the calls were wrong.
- **The render stopped on `StepPlaceOutOfRange`** (22:27Z and 22:30Z on 12-10) after a split scenario's steps moved. A step link past its scenario's end in an interaction's pair is now kept as `step_pair_broken` (b4e2136a8). A screen's or control's own step link past the end still stops the read, by the person's decision ("you don't drop, you raise an error", b397496fb), but screens and controls link stories and scenarios only since d872bef19. Fixed.
- **Pairs kept pointing at old steps after renames and new Thens.** `ux.md:191` promises that the Stories tools "rewrite every link", but adding or removing a Then changes which Thens a When has, and no Stories tool re-pairs the interaction. Open.
- **`screen.remove_interaction` could not find an interaction after a rename** ("panes on and off has no interaction 'the Person turns the Knowledge Graph app pane on …, its app starting'", four times). Cause: interactions are matched by their name or the last part of their path (`cdd_guidance/practices/ux/model/nodes.py:268-276`), and the name is the When's words. f6b183fcd made the tools find the screen's children through the graph's edges, but the match is still by name. Open.
- **Two interactions on one screen had one name**, "the chat bar shows its status row", and a third was named "… 2". Same cause: names copied from the When's words collide. Open.
- **"error stuff disappeared from the screens".** Open Failure From Its Icon lost every pair, so each of its scenarios fell back to the plain chat bar, and nothing reported a shown story whose scenarios reach no state. Open.
- **"no screen for this story"**: a scenario of View Changes In Every UI was placed on no screen, and no check reported it. Open.

**Fix at the source:** have `step.rename`, `scenario.new_step`, `step.remove` and `step.new_continuation` re-pair, or mark broken, every interaction that links the scenario they change. Find interactions in the screen and control tools by path, and give each a name of its own instead of the When's words. Add a rule that every scenario of a story a screen shows reaches a screen, through its pairs' interactions.

## 6. The format writers cannot write some node kinds

A node edit writes its own lines in each active format. Where a format has no writer for that node kind, `harness/graph/persistent_node.py` answers "cannot write one … 's own lines yet", the edit waits in the change log, and every later edit to that file waits behind it. Since 31c956233 (01:27Z), an edit of a fact a format leaves out passes that format: the node names the fact it edits (`fact_edited`), and the format's adapter lists the facts it leaves out (`facts_left_out`). drawio and whiteboard list interactions; html lists none.

- **Python could not write a Scenario's own lines** (GitHub #188, opened 04:55Z): an outline's example lines never reached the Python story test. Fixed in 26a3658b6 (05:09Z) for Python and 8bbe9380e (05:14Z) for TypeScript and JavaScript; the waiting changes still need a `graph.synch` replay, and #188 is to close.
- **Python could not write a Story's own lines**: three new scenarios added with `story.new_scenario` never reached the story's Python test code (debug report `20261211T001500`, 00:15Z; GitHub #179). Fixed in 7b8a731ee (00:05Z), closed 00:16Z; the Saving chat's list still calls it open, and changes 10, 11 and 32 still need a `graph.synch` replay.
- **html cannot write the UX map's own lines** (GitHub #190): a new screen waits in the log. Open.
- **drawio, whiteboard and html could not write a screen's own lines** for `set_interaction_pair` (debug report `20261211T014500`, 01:45Z, written before the 01:53Z server start served 31c956233). drawio and whiteboard: fixed by 31c956233 (#184). html: open, as its adapter lists no facts it leaves out.
- **json cannot add a region to a screen whose empty regions list has interactions after it** (`screen.new_region`, session error file 05:18Z), so four screens of the regeneration have no panes: panes below the panel, arranging panes, panes following a parent, and File Explorer alone. Cause: the json writer finds the new part by reading the file again and looking up the line that names it (`cdd_guidance/practices/ux/model/json/nodes.py:312-343`), which fails for an empty list followed by another key. Open.
- **`screen.new_interaction` was refused the same way** on the drive-child-windows screen, a screen with regions but no interactions key, so the three Filter Other Practice pairs stayed on the wrong screen and the UX map regeneration stopped. Open.
- **Eight screens folded into others stay in `ux.json`, empty**, because no node tool moves a screen's story and scenario links to another screen, against `node-tools-cover-the-schema`. Open.
- **Scenario files and the story map answered "cannot write this edit on its own lines yet"** (`cdd_guidance/practices/stories/model/opened_story_map.py:121`), and then `step.remove`, `step.rename`, `epic.move_under`, `story.move_before` and `increment.add_story` all waited behind it. The waits behind it were fixed: a format that fails during `graph.synch` fails alone and the synch goes on with the others (fd886a5df, 01:39Z). The refusal itself stays for any edit no writer takes; 26a3658b6 still refuses a step put in or moved in a shared Python story file. Open for those edits.
- **The Python story-test formats could not follow a story moved to another sub-epic** ("no StoryNode … push-work on its story map", GitHub #183). Fixed in 200f81f87, c60301a5f and 9c2ce05c3 (01:28Z to 02:47Z); #183 closed 02:39Z.
- **`scenario.new_example` was refused "is not a Scenario Outline"** right after `scenario.make_outline`, when four were sent at once; one at a time works. Root cause not found: concurrent edits to one file read the outline before it is written. On the Saving chat's card 78132ba04fb0, not started. Open.
- **`graph.synch` failed with an IndexError** replaying an And step (`cdd_guidance/practices/stories/model/markdown/nodes.py:177`, `synch-indexerror-20261211.txt`, 00:35Z). Fixed: a step past the lines a scenario holds now fails for that format alone (91accce24, 00:39Z), and a renamed step keeps its path when a format behind finds it (1e1e35113, 00:20Z).
- **Screen tools reached a plain graph node** with no model behind it: `'Node' object has no attribute '_child_lists'`, `… 'interactions'`, and "no Screen at 'guidance-page/guidance-page-panes'". Fixed in f6b183fcd (23:45Z on 12-10) and a79bfe13a (00:05Z): the interaction tools find a screen's or control's interactions through the graph's edges.
- **No node tool made a scenario an outline or added an example**, so Scribe was blocked and robots split Example blocks into scenarios instead. Fixed in 54d54ae66 (00:14Z).

**Fix at the source:** give html's adapter the facts it leaves out (a screen's interactions) and a writer for a new screen on the UX map (#190). Fix the json writer for an empty list followed by another key. Add a node tool that moves a screen's story and scenario links to another screen. Add one spec that runs every node tool of each practice over every active format for every node kind its `schema.yaml` declares, so a missing writer fails a spec instead of waiting in the change log. Replay the waiting changes with `graph.synch` and close #188.

## 7. UX map edits and graph builds are slow and fragile

- **One `ux-map.new_screen` took over a minute, a batch of 26 UX edits ran six minutes and the server died at 05:07:06Z; after the restart one `graph.batch` on `ux.json` held a thread over 60 seconds** (the lead's note on GitHub #189). Cause: each new screen, region or control writes every held edit to disk (`file_texts.write_held()`), reads the whole 4,820-line `ux.json` again (`cdd_guidance/practices/ux/model/graph_reading.py:153-159`), and places every node of the map again (`json/nodes.py:288-294`, `:342`). So each edit costs a whole map read, and a batch writes the file once for each edit instead of once at the end. Open.
- **The server died twice with no cause logged**: at 20:39:05 local on 12-10 (01:39Z on 12-11, before the 01:53Z start), and at 05:07:06Z on 12-11 mid-batch. The server log's last lines before 05:07:06Z are an ordinary queue refusal; the front door only says the server "is dead". Nothing records the process's exit code or a Python fault. Open.
- **Validate held a thread over 60 seconds** (GitHub #189): board answers re-read every ticket's validation reports and the runtime file on each call. Fixed in 661cfb32d (05:03Z), b67c5734f and 4cdda2b7f; #189 is to close.
- **Validate waits behind whole-graph rebuilds** started by each changed-file check (GitHub #187, opened 04:43Z): `session.check_changed_artifact` rebuilds the whole graph in the worker for each edited file. Open.
- **A refresh of one file took minutes**: `ux.json` (GitHub #186, closed 02:13Z), and one scenarios file still running after four minutes on 2026-12-10. The scenarios file: open, same cause as #187.
- **The graph build lost its answer file** ("No such file … answer-11.json", 13 times in the session error file): a newer build deleted it while the worker read it again. Fixed in ce6cee72f, bacd29d0a, 675b81b4a, b90f18ab8 and afb15791b (05:01Z to 05:14Z); two follow-up cards remain in the Saving chat.
- **The render hung 300 seconds, was cut off by a restart, and read `ux.json` from a stale graph after a hand edit.** Open, same cause as the first bullet.
- **Node tools hung for minutes after a restart** (`scenario.new_step`, `increment.add_story`, GitHub #174) waiting on a whole refresh. Partly fixed: an edit holding the change log no longer waits for the warm read (2107e2642, 01:47Z), and a refresh lets the graph's reads go while its worker builds (aac8cbb75, 00:44Z). #174 is still open.
- **Writes failed with "Invalid argument"** on `.sessions/main/edited-graph.json` (from 12-07 to 19:05Z on 12-10), a screen's `.dc.html` (21:56Z) and a story test file (00:05Z and 00:06Z on 12-11). Cause, now traced: Windows refuses to open a file for writing while another process maps it, and `git diff` maps each tracked file it reads. Fixed in 98250efaf (00:30Z), which writes whole files by staging beside and swapping in and stops tracking `edited-graph.json`, and d050d7792 (00:33Z) for the canvas render. No such failure since.
- **The render failed with "'DesignCanvas' object has no attribute 'launch_in_play'"** at 04:38:04Z, 35 seconds after 2268bd996 (04:37:29Z). The server, running since 03:01Z, had loaded `harness/design_canvas/canvas.py` before the commit, and imported `story_canvas.py` for the first time after it, so the new caller met the old class. Open.
- **The render stopped on set-up errors**: no fixtures builder (`FixturesNotBuilt`, which led to a hand-built page the person threw away), no UX map at the chosen root, and a scope link to nothing after the scope was widened to every epic (both in `harness/.context/ux/corrections.log`). Open.

**Fix at the source:**

- **Slow UX map edits:** in the UX writers, place only the new record and shift the later nodes by the lines added, and leave a batch's writes held until it ends.
- **Rebuilds (#187):** re-read only the changed file's nodes on each change check (the node freshness design).
- **Server deaths:** have the server write a Python fault (`faulthandler`) to a file, and the front door log a dead server's exit code, so the next death names its cause.
- **Half-changed code (`launch_in_play`):** import every practice module when the server starts, so a running server runs one version of the code until the next `cdd.restart`. This keeps the 2026-12-08 decision that the stable lane serves the checkout from disk. The earlier draft's "serve robots' changes only after their commit" would have reversed that decision, and is dropped.

## 8. Reviews reached the person before the change was on the canvas

- **"not a single one of these looks done, am I looking at the right canvas?"** The review named a version not yet published; the published canvas was rendered at 20:31, before the UX map's pairs were written at 23:28 (both local times on 12-10). Open.
- **"the stories do nothing on click"** came back on a second review sent the same way, with a placeholder for the version. Open.
- **The failure dashboard review reached the person empty**, "(written when published)". Open.
- **"wrong, see my comments"** on the failure icon review: earlier comments on the same story had not been folded in before the review was sent. Open.

The robot brief now says the lead renders, publishes and walks every version before a review (cf25e12a7, dea7b56d8), but that is prose a robot can skip, and on 2026-12-11 a review of this very file reached the person before the file was corrected.

**Fix at the source:** record on each canvas version the source files and times it was rendered from; `render_story_canvas` and publishing answer "stale" when a scenarios file or `ux.json` changed after it; a review step must name a version that is published.

## 9. Scenario rules and content

- **Example blocks were split into scenarios of their own**, then the person corrected it: an Examples block is a set of examples that run through the same steps. The sweep was undone through node tools. Fixed in content.
- **`outline-requires-many-permutations` now reports the merged two-example outlines** (`cdd_guidance/practices/stories/stories.md:207`, `rules/scenarios.py:111`), which conflicts with the person's rule. Open.
- **"isn't this a separate scenario?"** on an `##### Example:` block holding steps; seven such blocks remain in scenario files, a second form of example the guidance allows. Open.
- **"impossible"**: a scenario for a board address that cannot happen. Open.
- **"what the hell are you saying here?"** on a Then about a whiteboard being listed. Open.
- **"it's hidden, you need to state that the whiteboard OPENS"**: the scenario ended before the outcome the person cares about. Open.
- **"where does billing report come from? without that context why would we care"**: an example named with no Given saying what it is. Open.
- **The Practice Explorer story showed the Knowledge Graph app** ("the screen shows a knowledge graph, not a story explorer"): a sweep renamed its steps to the Knowledge Graph app while the story still says Practice Explorer, and the UX map paired it to the graph's screen. Open.
- **"all these stories work; none belong in this increment"**: built stories were still in the increment and the explorer. Open.
- **Track Changes In Git and Sync Session Branch With Git were one sub-epic kept in two places.** Open.
- **A scenarios file's domain terms and evidence still say "failure message"**. The tool now exists: `story.edit_description` on a scenarios file writes the story's Domain terms and Evidence there (5f4a55b2f, 00:56Z). The content is open.

**Fix at the source:** change `outline-requires-many-permutations` so examples that run through the same steps form an outline whatever their number; allow one form for examples, and have validate report the `##### Example:` form; add judged checks for a Then a reader cannot place on the screen and an example with no Given that says what it is; give sweeps that rename steps the story's own subject to check against.

## 10. The brand is not recorded where the render reads it

- **The page "completely ignores the abd-branding design system".** Cause: `brand-is-opt-in` (`ux.md:240`) is right, but this project's opt-in lives only in the session's robot brief, not on the UX map's theme in `ux.json`, which the render reads. The page was restyled in the brand's engineering mode (88fcda286): redrawn, not published. The record of the opt-in is open.

**Fix at the source:** record the brand on the UX map's theme in `ux.json`. Add a rule that the prototype's colours come from the theme's tokens.

## 11. New requirements the person gave as comments

Not defects; each is now in a scenario and belongs in the batch of checks.

- Do not change the pane order when a pane is turned on or off.
- A pane's app turns yellow while starting, green when running, red when it fails, with the failure icon; the dot before the app turns yellow too.
- A pane opened with nothing selected opens on the session, else on main.
- "assume this still installs latest if we are behind?" (a question about the version line).
- Track changes needs View Changes In Panel, View Changes In Every UI and Push Change On Accept.
- Show what a change looks like in the Story UI, the story editor, the design canvas, the Knowledge Graph's class view, and the file and folder tree.
- "why would the work collapsed be here?" (a control in the wrong place).

---

## Why validate did not catch each theme

1. **Two definitions of a screen.** `screen-is-a-combination-of-views`, `story-is-a-user-goal` and `build-as-the-app-is-built` have no graph rule (`rules/screen_rules.py` checks only the story budget, domain names and whole pairs), and the procedural files carry a definition of their own that no rule reads.
2. **Words, not screens.** The rules that exist are the cause: `every-scenario-has-a-state` matches the scenario's name in the prototype's text, and the walk compares text and runs each screen outside the canvas.
3. **Drawn from scratch.** `controls-match-interaction-decisions` ("no invented affordances") and the Stories rule `do-not-invent-requirements` are prose with no check; `screen-files-from-production` calls a prototype "not built yet" instead of wrong when the product has the view.
4. **Mixed groupings.** No rule reads the canvas's step groups or the states a screen is handed; nothing compares them with the scenario's pairs.
5. **Stale pairs.** Since b4e2136a8 `interaction-carries-a-whole-pair` reports a broken pair; before it, the broken pair stopped the graph, so validate failed with the same error. Finding by name is in the tools, which validate never runs, and no rule checks that each scenario of a shown story reaches a screen.
6. **Writers.** Validate reads files; it never runs node tools, and a queued edit leaves the files valid but behind.
7. **Speed.** Not a content rule; no spec times a node edit against the real `ux.json`, though the robot brief asks for a one-second spec on node edits.
8. **Stale reviews.** No rule reads the queue or compares a version's age with its sources.
9. **Scenario content.** `outline-requires-many-permutations` reports the person's preferred form; the rest needs a judge, and judged candidates are listed, not decided.
10. **Brand.** `brand-is-opt-in` has no check, and no rule compares the prototype's colours with any token file.
11. **New requirements.** Nothing to catch.

---

## Fix plan for the UX mockup tools

The person's order: fix the UX mockup tools first, then redo the design canvas completely with them. Each step names the theme it removes and the files it changes. Steps 1 to 4 are the card "Find why actions-validate misses the canvas issues and fix the root causes"; steps 5 to 12 are the card "Fix the UX for every canvas issue and test them in one batch". The Saving chat is stopped, so the shared graph writers are Analyst's. The canvas rebuild waits until step 12 passes.

**Guidance (themes 1, 3, 9, 10)**

1. Give a screen one definition. Take it out of `guidance/shared.md` (lines 3-11), `guidance/ia.md` (lines 7 and 13-19) and `guidance/mockup.md` (line 13), and have each point at `ux.md`'s rules. Change `ux.md:16` and `:45` to one page per combination of views. Add to `screen-is-a-combination-of-views` what an outline whose examples change the views does.
2. Make porting the product's own view the path whenever the product has it: `ux.md` step 10 and `story_canvas.md` `written-from-scratch`. Add a step before any screen is drawn: open the running app, list each view the screen shows with its source file, and port it. Add the same "carried-over behaviour is read from the code" step to the Stories scenarios fidelity. Record this project's brand on `ux.json`'s theme (through a node tool, by Mockup).
3. In the Stories practice, change `outline-requires-many-permutations` so examples that run through the same steps are one outline whatever their number, and allow one form for examples.

**Validate checks (themes 1, 2, 3, 5, 9, 10)**

4. Replace `every-scenario-has-a-state`'s name match (`canvas_rules.py:92`) with a check, by the pair's path, that each user-facing pair of a shown story has an interaction and that its action changes the session state. Add these rules, each with its failing and repaired example in `rules/canvas_rule_examples.py`:
   - `screen-is-a-combination-of-views`: two screens with one set of views;
   - every scenario of a shown story reaches a screen;
   - a prototype drawing a pane the UX map names a production view for (`screen-files-from-production` made a violation there);
   - a pane drawn twice;
   - colours outside the theme's tokens;
   - the `##### Example:` form reported.

   The judged checks of theme 9 go on the Stories practice's judged rules.

**Render and walk (themes 2, 4, 8)**

5. Make the scenario's own grouping the only one: `_grouped` ends each group on the last Then that answers a When, the Givens alone first, whichever screens carry the pairs (`story_canvas.py:463-483`, `_action_ends` corrected). A group's state is its pair's state, none for the Givens (`project_story_canvas.py:602-608`). Leave empty epics out in the render and drop the after-render script.
6. Walk the real canvas in a browser: pick each scenario in its explorer, click each line, and compare what is drawn before and after each action, not only the text (`screen_walk.py`). Record on each version the sources and times it was rendered from, and have render and publish answer "stale" when a scenarios file or `ux.json` changed after.

**Node tools and writers (themes 5, 6)**

7. In the UX node tools, find interactions by path (`nodes.py:268-276`) and give them names that do not collide. Have the Stories step tools re-pair, or mark broken, the interactions of the scenario they change. Add a tool that moves a screen's story and scenario links to another screen. Fix the json writer's new region and new interaction for an empty list followed by another key (`json/nodes.py:312-343`).
8. Writers:
   - give html's adapter the facts it leaves out (a screen's interactions) and a writer for a new screen on the UX map (#190), as drawio and whiteboard have had since 31c956233;
   - write a step put in or moved in a shared Python story file;
   - add a spec that runs every node tool over every format for every node kind in each `schema.yaml`;
   - replay the waiting changes with `graph.synch` and close #188.

**Speed and the server (theme 7)**

9. Place only the new record in `ux.json` instead of reading and placing the whole map again, and keep a batch's writes held (`graph_reading.py:153-159`, `json/nodes.py:288-294`). Add a spec that one UX node edit on a real-size `ux.json` writes within a second.
10. Re-read only the changed file's nodes on each changed-file check, so validate stops waiting behind whole rebuilds (#187, the node freshness design).
11. Make the server's deaths and half-changed code visible and impossible:
    - the server writes a Python fault to a file and the front door logs a dead server's exit code;
    - the server imports every practice module at start, so it runs one version until `cdd.restart`;
    - a heavy spec replays the 26-edit `graph.batch` on `ux.json` (written by the robot, run by the lead).

    The "Invalid argument" write failures are fixed (98250efaf, d050d7792); their heavy spec `harness/process/file_swap_heavy_spec.py` goes in the lead's heavy run.

**One batch of checks (all themes)**

12. Turn every open issue in this file into one batch of checks (validate rules, specs and the browser walk), run it on the current canvas to see each fail, fix the tools until the batch passes, and only then hand the canvas rebuild to Mockup. The recheck card walks every issue again on the rebuilt canvas.
