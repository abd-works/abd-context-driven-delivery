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
