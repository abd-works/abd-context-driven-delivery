## Story: Replay Change Log On Load

### Domain terms

- ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++ — the session's JSONL record of every edit not yet held by the saved graph and every active format, `change-log.jsonl` beside the checkout's saved graph in `.sessions/main`, where a log a session kept in its own folder is moved as the graph loads, never committed
- ++[Node Change](../../../../harness/graph/.context/change-log-persistence-model.md#nodechange)++ — one edit as the node tool that made it was called: its position in the log, the node path, the operation with its arguments, and where it came from
- ++[Graph](../../../../harness/graph/.context/change-log-persistence-model.md#graph)++ — the session's knowledge graph, which loads from its saved graph, answers its active formats, and synchs them

### Evidence

| Source | Note |
|--------|------|
| `.sessions/main/plan-change-log-persistence.md` | the plan, its decisions of 2026-12-08 and its increments |
| `harness/graph/.context/change-log-persistence-model.md` | the approved object model: *PersistentNode*, *ChangeLog*, *NodeChange*, `Graph.active_formats`, `graph.synch` |
| commits `4d85fa9fb`, `9a45ce037`, `d2f166d87` | Observed for Stories markdown and the Story UI; every other practice and format is Intended |

---

## Behaviors

#### Scenario: Changes after the saved position are replayed when the graph loads

*Given* the saved graph holds the changes up to position *4*  
  *And* the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++ holds change *5*, the rename of *Add Book* to *Add One Book*

```realization
// the saved graph holds the changes up to position 4
saved = SavedGraph.load(folder)
// the Change Log holds change 5
log = new ChangeLog(folder / "change-log.jsonl")
```

*When* the ++[Graph](../../../../harness/graph/.context/change-log-persistence-model.md#graph)++ loads from the session's folder

```realization
graph.load(folder)
  -> log.after(saved.log_position)
  -> change.replay_on(graph)
```

*Then* the ++story map++ holds the story *Add One Book*  
  *And* the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++ still holds change *5* once, not twice

#### Scenario: A log line that does not parse is refused naming the file and the position before it

*Given* the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++ ends with a line cut short after change *5*  
*When* the ++[Graph](../../../../harness/graph/.context/change-log-persistence-model.md#graph)++ loads from the session's folder  
*Then* the load is refused, naming `change-log.jsonl` and position *5*  
  *But* no change after position *5* is replayed
