# Prism-2: A trip of the story map through draw.io and back rewrites links the person wrote: drops `#story-` anchors and points stories at other files

- **Charter:** 2, Renders keep what files hold (card 1d2d439aa2d5)
- **Tester:** Prism
- **Story:** Take Practice Artifacts To Other Formats And Back > Take Artifact To Another Format And Back, scenarios "Keep the words a story map's drawing cannot hold" ("story-map.md is as the person wrote it") and "Link each story of a drawn story map to the file that writes its scenarios, in every layout".
- **Module and class:** the Stories markdown adapter writing the story map from the graph-drawn model (`cdd_guidance/practices/stories/model/markdown/`, story map links; `harness/guidance/practice_formats.py` `PracticeFormats.graph_drawn`).
- **Severity:** question (the links come from the graph by design; whether a render may overwrite a link the person wrote, and drop the anchor of a file holding one story, is for the supervisor to answer)

## Steps

Sandbox server 48102, clone at 834b670f4, main session, `.context/story-map.md` and `.context/story-map.drawio` as committed.

1. `render.render {"guidance":"stories-story-map","format":"drawio","paths":".context/story-map.md"}` (repeat until it is not "still running").
2. `render.render {"guidance":"stories-story-map","format":"markdown","paths":".context/story-map.drawio"}`.
3. `git diff -U0 .context/story-map.md` and compare each heading by its `id:` mark.

## Expected

Every heading the person wrote comes back as written (scenario "Keep the words a story map's drawing cannot hold"). A link anchored at `#story-<name>` keeps its anchor when the target file holds that `## Story:` heading.

## Actual (besides the sub-epics of Prism-1)

- 10 links lose their anchor though the target file holds the story heading, each in a file holding one story, e.g. `[Call CDD Tool Through MCP](...invoke_guidance_through_slash_commands_story.test.md#story-call-cdd-tool-through-mcp)` becomes `(...invoke_guidance_through_slash_commands_story.test.md)`; also Describe Existing Artifacts, Generate Fidelity Artifact, Suggest Next Command, Send Failure To Be Fixed, Remove Older Versions When Keeping A Release, Record Module Measures As Node Facts, Check Code Metrics Against Clean Engineering Limits, Report Runtime Dependency That Should Be Owned, Create Whiteboard Artifact For Fidelity File.
- `View Fidelity Files` (`st-4chx4j`) was linked to the board's `review_fidelity_outputs_on_board_story.test.md#story-view-fidelity-files`; it comes back linked to the chat bar's `guide_work_through_practices_in_chat_bar_story.test.md#story-view-fidelity-files`. Both files hold a `## Story: View Fidelity Files <!-- id:st-4chx4j -->` (one identity in two files), and the render picks one silently.
- `Push Work From Chat Bar` was linked by the person to `../space/repo/session_to_main_spec.py`; it comes back linked to `steer_sessions_story.test.md#story-push-work-from-chat-bar`.
- 6 stories with no link gain one (e.g. Check A Class's Members Are Gathered By Concept), which looks right.

None of these appear in `migrate`, so the agent is not told the person's links were replaced.

## Tier that should catch it

Unit: `story_map_links_spec.py` and `markdown_story_map_round_trip_spec.py` check links drawn from a graph, but not a trip over a file whose links the person wrote with anchors to single-story files, or to a file other than the one the graph picks.

## Triage (Quill, card ca31a9e44653)

Reproduced in an in-process session render (story map with a link anchored at a story file that holds one story, and a story linked by hand to a `.py` spec): the trip back to markdown dropped the anchor, as reported. The cause is Prism-3's (card fff549acdb7c): the render back drew the map from the graph's model of `story-map.md`, whose links the graph works out itself, instead of reading the drawing and keeping the lines of the markdown it writes over. Commit 686352217 fixes both: the drawing is read itself, and each heading whose words are unchanged comes back as the person wrote it, link included (`ReplacedOutline`).

- **10 `#story-` anchors dropped:** confirmed, minor (a person's line rewritten silently). Fixed by 686352217. The graph linking a single-story file without an anchor (`GraphStoryLinks`) is by design for links it writes; it no longer writes over the person's.
- **Push Work From Chat Bar pointed from `session_to_main_spec.py` to its story test:** confirmed, same cause, fixed: the person's link is kept on a trip.
- **View Fidelity Files pointed at the chat bar's story test:** the trip keeps the person's link now. Which file the graph picks is works as intended given the data: two story files carry `## Story: View Fidelity Files <!-- id:st-4chx4j -->`, one identity in two files, which is the copied-identity case of Scout-4 (Dash, card ebd534c908de), not a render defect.
- **6 stories gaining a link:** works as intended as a question of links, but a trip that only reads the drawing back no longer adds them; the story map's tools add them when they save.
- **Nothing in `migrate`:** nothing is replaced now, so nothing is listed.
- **Test that holds it:** `cdd_guidance/practices/stories/story_map_drawing_rendered_back_heavy_spec.py`, "with nothing changed" (anchored single-story link and a hand link to a `.py` file; red before 686352217, green after).
- **Found on the way (not fixed):** a story map with no front matter comes back from the trip wrapped in the discovery document (front matter, `---` and a stock "Scope boundary" section the person did not write); seen before and after the fix.
