# Design note: a whiteboard render writing its own board (card f2cfdba0ee64, Quill)

## What happens today

- `Render.render(..., format="whiteboard")` saves the `.whiteboard` file (`RenderedFile.save`) and answers a `SavedBoard`: `board` (the address kept in the file's `board` field), `batches` and `publish`.
- `batches` is `Whiteboard.batches(previous)` (`harness/whiteboard/whiteboard.py`): ArtifactData `batch` entries, `{op, collection, doc_id, data, if_version}`, at most 50 to a batch and under 900 KB. The kept source document goes into `board/document-N` records of at most 200 KB each.
- `publish_board` is an `@agent_instructions` text only: the agent writes each batch with the ArtifactData tool, or creates the Whiteboard artifact and calls `record_board`. The server sends nothing.

## Why the server cannot send the batches itself

A Whiteboard artifact's store is reached only through the Claude client's artifact tools: ArtifactData in the Claude app, or `db_get`, `db_list` and `db_write` on the claude-artifacts MCP server. Both run in the person's Claude client, under the person's claude.ai session. The cdd server is a local Python process. It holds no claude.ai credential, and no documented endpoint for an artifact's store exists that it could call with one. Taking the person's session token to call it would mean the server handles a credential it was never given. So, as the card says, the work stops at this design note: no code change.

## What goes wrong for an agent today, which a fix must answer

1. **A sub-agent has no ArtifactData tool.** Only the chat the person talks to has it, so a robot's render leaves the board unpublished.
2. **`db_write` takes another shape.** Its ops are `{op: set|merge|update|delete, path, data, ifVersion}`, from 1 to 50 a call. `Whiteboard.batches` writes `collection` and `doc_id`, and its `if_version` comes only from versions the `.whiteboard` file kept from an earlier store read. A rendered file keeps none, so every write to a record already on the board, deletes included, is refused for want of `ifVersion`.
3. **The first publish of a model board is large.** The domain model board's batches held 185 operations, among them a 189 KB copy of the markdown in its document records. Pasting that through a chat costs the context it fills, and one refused op makes the agent send it all again.

## Proposed path, once the person chooses how the store is reached

- **Batches saved, not answered.** The render saves its writes beside the board file, `<name>.whiteboard.batches.json`. The result names that file and how many writes and calls it holds, instead of carrying the writes in the chat.
- **Writes in `db_write`'s shape.** Batches are cut at 50 ops, each op written as `path` (`board/meta`, `board/document-0`, `elements/<id>`) with `ifVersion`.
- **Versions read first.** A `publish_board` tool on Render takes the store as the client read it (`db_list` of `board` and `elements`, saved by the agent to a file it names). It answers the writes against that read, `Whiteboard.batches(previous)` with every record's version, so no write goes out without the `ifVersion` it needs and nothing a person moved is rebuilt.
- **Who sends:** one of these, for the person to choose.
  - **A. The chat sends (no credential).** A robot that renders a whiteboard hands the saved batches file to the live chat that has the artifact tools, through `harness/chat` (reaching a live Claude Code chat) or the prompt queue. That chat sends the calls in order. This needs no credential and could be built now.
  - **B. The server sends.** Possible only if Anthropic offers an artifact store API with a token the person grants cdd, such as by OAuth. Until then this path is closed.

## Open question for the person

Choose A (the robot hands the saved batches to the chat with the artifact tools) or wait for B (a store API the server may call). Owner: the person running the every-view-reads-the-knowledge-graph ticket.
