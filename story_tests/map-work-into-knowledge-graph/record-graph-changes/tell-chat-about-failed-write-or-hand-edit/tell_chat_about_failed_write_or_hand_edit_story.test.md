## Story: Tell Chat About Failed Write Or Hand Edit

### Domain terms

- ++[Persistent Node](../../../../harness/graph/.context/change-log-persistence-model.md#persistentnode--modelnode)++ — the base node every practice's node class extends; each base edit keeps its change in the log, saves the node in the graph's JSON, and writes its own lines in every active format
- ++[Failed Write](../../../../harness/graph/.context/change-log-persistence-model.md#failedwrite-value-object)++ — a change a node could not write in one format: the change, the format, the file and the error
- ++[Hand Edit](../../../../harness/graph/.context/change-log-persistence-model.md#handedit-value-object)++ — a change someone made to a format's file outside the tools, found when the kept text of the file no longer matches it
- ++[Write Failures Told](../../../../harness/graph/.context/change-log-persistence-model.md#writefailurestold-interface)++ — how a node reaches the chat; the session's sends each failed write and hand edit to its chat

### Evidence

| Source | Note |
|--------|------|
| `.sessions/main/plan-change-log-persistence.md` | the plan, its decisions of 2026-12-08 and its increments |
| `harness/graph/.context/change-log-persistence-model.md` | the approved object model: *PersistentNode*, *ChangeLog*, *NodeChange*, `Graph.active_formats`, `graph.synch` |
| commits `4d85fa9fb`, `9a45ce037`, `d2f166d87` | Observed for Stories markdown and the Story UI; every other practice and format is Intended |

---

## Behaviors

#### Scenario: An edit on a file changed by hand reads the file again and keeps the hand edit

*Given* the markdown format is active for the story map  
  *And* someone added the line *Note: check prices* to `.context/story-map.md` by hand

```realization
// someone added a line to the story map by hand
texts.of(story_map_file)
```

*When* the **Person** renames *Add Book* to *Add One Book*

```realization
story.persist(change)
  -> story.write_in("markdown", change)
    -> graph.refresh([story_map_file])
    -> NodeLines.write_over(lines)
```

*Then* `.context/story-map.md` holds *Add One Book*  
  *And* `.context/story-map.md` still holds *Note: check prices*  
  *And* the markdown format has passed the rename in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++  
  *And* the chat is sent nothing

#### Scenario: A hand edit that removed the node is told to the chat and the edit waits

*Given* the markdown format is active for the story map  
  *And* someone renamed *Add Book* to *Add A Book* in `.context/story-map.md` by hand  
*When* the **Person** renames *Add Book* to *Add One Book*  
*Then* the chat is sent a ++[Hand Edit](../../../../harness/graph/.context/change-log-persistence-model.md#handedit-value-object)++ of `.context/story-map.md` holding *Add A Book* as the difference  
  *And* `.context/story-map.md` still holds *Add A Book*  
  *And* the markdown format stays before the rename in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++

#### Scenario: A write that fails is told to the chat and the format stays behind

*Given* the drawio format is active for the story map  
  *And* `.context/story-map.drawio` cannot be written  
*When* the **Person** renames *Add Book* to *Add One Book*  
*Then* the chat is sent a ++[Failed Write](../../../../harness/graph/.context/change-log-persistence-model.md#failedwrite-value-object)++ naming the rename, the drawio format, `.context/story-map.drawio` and the error  
  *And* the drawio format stays before the rename in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++  
  *And* the markdown format holds *Add One Book*

#### Scenario: The chat applies the hand edit and the file is written again

*Given* the chat was sent a ++[Hand Edit](../../../../harness/graph/.context/change-log-persistence-model.md#handedit-value-object)++ of `.context/story-map.md`  
*When* the **Agent** applies the edit through the story map's node tools  
*Then* `.context/story-map.md` holds the edit and every change the log held for it  
  *And* the markdown format has passed every change in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++

#### Scenario: With no chat to tell, the failure is written to the log of the server

*Given* the ++[Graph](../../../../harness/graph/.context/change-log-persistence-model.md#graph)++ is held by no session  
*When* a write of `.context/story-map.md` fails  
*Then* the failure, naming the change, the format, the file and the error, is written to the server's log  
  *But* the edit is not refused
