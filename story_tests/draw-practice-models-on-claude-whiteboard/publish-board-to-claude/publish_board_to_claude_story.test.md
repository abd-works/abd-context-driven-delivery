---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Epic: Publish Board To Claude <!-- id:ep-b3g5zv -->

Map: [story-map.md](../../../.context/story-map.md#e-publish-board-to-claude). Acceptance tests: `cdd_guidance/actions/render/render_spec.py` for what the Render action records and tells the agent, `harness/whiteboard/whiteboard_spec.py` for where the address is kept. The Files app opening the board is in [open_files_in_files_app_story.test.md](../../review-generated-work-in-file-viewer/open-files-in-files-app/open_files_in_files_app_story.test.md).

### Domain terms

- whiteboard file: a `.whiteboard` file a practice renders its diagram to, such as `.context/story-map.whiteboard` (`harness/whiteboard/whiteboard.py` *Whiteboard*).
- board: the Claude Whiteboard artifact the agent creates for the whiteboard file, through Claude's own Artifact tool, which CDD never sees. Its address is kept in the whiteboard file itself, as the file's `board` field (`Whiteboard.board_of`), never in the board's store.
- record board: the Render action's tool the agent calls with the whiteboard file and the board's address once the board is created (`render.record_board`).

## Story: Create Whiteboard Artifact For Fidelity File <!-- id:st-8trf2c -->

Requested 2026-11-16, "Whiteboard entries open the board": a published board's address is recorded, so the Files app's whiteboard entries open the board instead of saying it is not published yet. Requested again 2026-11-24, "the goal is the claude artifact you must create the artifact when creating the whiteboard and add link it to the file": a whiteboard render is not finished until its board exists in Claude and the file holds the board's address.

#### Scenario: Rendering a whiteboard file never published finishes by creating its board <!-- id:sc-6fu7yr -->

*Given* the session holds `.context/story-map.md`, and no `.context/story-map.whiteboard` yet <!-- id:st-oa5gm1 -->
*When* the agent renders the story map to the whiteboard format <!-- id:st-0r2b6o -->
*Then* the render answers with no board and with `publish`, telling the agent the render is not finished until it creates a Whiteboard artifact titled after the file, writes the batches to its store, and calls record board with the file and the board's address <!-- id:st-qns3vi -->
*And* a robot or sub-agent that cannot reach the Artifact tool reports the board as unpublished, naming the file <!-- id:st-x8w3of -->

#### Scenario: Record the board a whiteboard file was published to <!-- id:sc-ougame -->

*Given* the session holds `.context/story-map.whiteboard`, and the file keeps no board address <!-- id:st-4eeq0j -->
*And* the agent rendered it and created a Whiteboard artifact in Claude titled after it <!-- id:st-c825lb -->
*When* the agent calls record board with the file and the board's address <!-- id:st-0ngcu9 -->
*Then* `.context/story-map.whiteboard` keeps that address in its `board` field, and every element it held stays as it was <!-- id:st-xq7y0u -->
*And* the next Files app listing opens the board from the whiteboard entry <!-- id:st-rq3m0y -->

#### Scenario: A board published again keeps one address <!-- id:sc-clat2t -->

*Given* `.context/story-map.whiteboard` already keeps a board address <!-- id:st-pymw38 -->
*When* the agent records a new address for the same file <!-- id:st-ndrtb6 -->
*Then* the file keeps only the new address, and the other whiteboard files in the folder keep theirs <!-- id:st-s2zj6f -->

#### Scenario: Rendering a published whiteboard file again keeps its board <!-- id:sc-oana0r -->

*Given* `.context/story-map.whiteboard` keeps the address of its board in Claude <!-- id:st-s8iubr -->
*When* the agent renders the story map to the whiteboard format again <!-- id:st-git715 -->
*Then* the saved file still keeps that address, and the render answers with it as board and with only the changed elements to write to it <!-- id:st-o26iva -->

#### Scenario: A whiteboard file that cannot be read is left for a person to repair <!-- id:sc-q2qk7p -->

*Given* `.context/story-map.whiteboard` holds text that is not a whiteboard file, such as a file cut off half way <!-- id:st-pn0pc1 -->
*When* the agent records the board it was published to <!-- id:st-5r70ci -->
*Then* the call is refused as an unreadable board <!-- id:st-5s9inq -->
*And* the file keeps what it held <!-- id:st-g6px48 -->

#### Scenario: Only a whiteboard file is published to a board <!-- id:sc-qeccj0 -->

*Given* `.context/story-map.drawio`, which is not a whiteboard file <!-- id:st-zmi5mo -->
*When* the agent calls record board with it <!-- id:st-kqh47e -->
*Then* the call is refused, saying only a `.whiteboard` file is published to a board, and nothing is kept <!-- id:st-vde8kr -->

#### Scenario: Only a board's address in Claude is recorded <!-- id:sc-qyqdou -->

*Given* `.context/story-map.whiteboard` keeps no board address <!-- id:st-zosq2e -->
*When* the agent calls record board with it and text that is not the address the Artifact tool answered (`https://claude.ai/artifact/<id>` or `https://claude.ai/code/artifact/<id>`), such as another site, a script link, an address followed by more lines, or nothing <!-- id:st-xt4mgy -->
*Then* the call is refused, naming the text, since the Files app sends the address to the chat as the person's own message <!-- id:st-ksjzek -->
*And* the file keeps no address <!-- id:st-l8zu54 -->

#### Scenario: A whiteboard file outside the project is not recorded <!-- id:sc-wh0yme -->

*Given* a whiteboard file in the folder above the project <!-- id:st-aoelr8 -->
*When* the agent calls record board with `../` and its name <!-- id:st-3u38q8 -->
*Then* the call is refused, as validate and the session's file tools refuse a path outside the session's roots <!-- id:st-tqjd79 -->
*And* the file keeps no address <!-- id:st-aldwsv -->

#### Scenario: Rendering to a whiteboard says how to publish it <!-- id:sc-njhkiv -->

*When* the agent renders a fidelity's file to the whiteboard format <!-- id:st-73021h -->
*Then* the render tells it to publish the board as part of the render: create a Whiteboard artifact titled after the file when the file keeps no address, else write only the changed elements to the board it keeps <!-- id:st-oqtbs2 -->
*And* to call record board with the file and the board's address after creating the board <!-- id:st-sqocpb -->
