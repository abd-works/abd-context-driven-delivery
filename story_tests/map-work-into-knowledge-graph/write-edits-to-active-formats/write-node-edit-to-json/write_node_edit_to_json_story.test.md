## Story: Write Node Edit To Json

### Domain terms

- ++[Persistent Node](../../../../harness/graph/.context/change-log-persistence-model.md#persistentnode--modelnode)++ — the base node every practice's node class extends; each base edit keeps its change in the log, saves the node in the graph's JSON, and writes its own lines in every active format
- ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++ — the session's JSONL record of every edit not yet held by the saved graph and every active format, `change-log.jsonl` in the session folder, never committed
- ++[Failed Write](../../../../harness/graph/.context/change-log-persistence-model.md#failedwrite-value-object)++ — a change a node could not write in one format: the change, the format, the file and the error

### Evidence

| Source | Note |
|--------|------|
| `.sessions/main/plan-change-log-persistence.md` | the plan, its decisions of 2026-12-08 and its increments |
| `harness/graph/.context/change-log-persistence-model.md` | the approved object model: *PersistentNode*, *ChangeLog*, *NodeChange*, `Graph.active_formats`, `graph.synch` |
| commits `4d85fa9fb`, `9a45ce037`, `d2f166d87` | Observed for Stories json and the Story UI; every other practice and format is Intended |

---

## Behaviors

#### Scenario Outline: Each practice writes its node's edit on the node's own lines in its json file

*Given* the json format is active for the {practice} practice  
  *And* `{file}` holds the {node} on its own lines

```realization
// the json format is active
graph.active_formats = ["json"]
```

*When* the **Agent** renames the {node} through its node tool

```realization
node.persist(change)
  -> node.write_in("json", change)
    -> NodeLines.write_over(lines)
    -> log.passed("json", change.position)
```

*Then* `{file}` holds the new name on the {node}'s own lines  
  *And* every other line of `{file}` is as it was  
  *And* the json format has passed the rename in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++

#### Examples

| practice | node | file |
|----------|------|------|
| UX | screen *Story Map* | `ux/ux.json` |

#### Scenario: A practice that cannot write json yet fails loudly and keeps the change

*Given* the json format is active for a practice whose nodes cannot yet write their json lines  
*When* the **Agent** renames one of its nodes  
*Then* the chat is sent a ++[Failed Write](../../../../harness/graph/.context/change-log-persistence-model.md#failedwrite-value-object)++ naming the rename, the json format and the file  
  *And* the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++ keeps the rename until the json format passes it

#### Scenario: A step added to a screen of a map kept as the graph's slice is one link in its json file

*Given* a screen of a UX map kept as the knowledge graph's slice in `ux/ux.json`, whose button carries out a When→Then pair of its story
*When* the **Agent** adds the pair's Then, by its path, to what the screen shows
*Then* `ux/ux.json` holds one link from the screen to the Then, keeping the Then's path  
  *And* every other line of `ux/ux.json` is as it was
*When* the **Agent** takes the Then out of what the screen shows
*Then* `ux/ux.json` is as it was before the Then was added
