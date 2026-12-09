## Story: Trim Change Log Once Every Format Holds It

### Domain terms

- ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++ — the session's JSONL record of every edit not yet held by the saved graph and every active format, `change-log.jsonl` in the session folder, never committed
- ++[Graph](../../../../harness/graph/.context/change-log-persistence-model.md#graph)++ — the session's knowledge graph, which loads from its saved graph, answers its active formats, and synchs them

### Evidence

| Source | Note |
|--------|------|
| `.sessions/main/plan-change-log-persistence.md` | the plan, its decisions of 2026-12-08 and its increments |
| `harness/graph/.context/change-log-persistence-model.md` | the approved object model: *PersistentNode*, *ChangeLog*, *NodeChange*, `Graph.active_formats`, `graph.synch` |
| commits `4d85fa9fb`, `9a45ce037`, `d2f166d87` | Observed for Stories markdown and the Story UI; every other practice and format is Intended |

---

## Behaviors

#### Scenario: Changes every active format and the saved graph hold are trimmed when the graph saves

*Given* the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++ holds changes *1* to *5*  
  *And* the markdown and drawio formats are active and have passed change *5*

```realization
// the markdown and drawio formats have passed change 5
log.passed("markdown", 5)
log.passed("drawio", 5)
```

*When* the ++[Graph](../../../../harness/graph/.context/change-log-persistence-model.md#graph)++ saves its JSON

```realization
graph.save_json()
  -> log.trim_to(5)
```

*Then* the saved graph holds log position *5*  
  *And* the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++ holds no change

#### Scenario: A change a format has not written stays in the log

*Given* the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++ holds changes *1* to *5*  
  *And* the drawio format has passed only change *3*  
*When* the ++[Graph](../../../../harness/graph/.context/change-log-persistence-model.md#graph)++ saves its JSON  
*Then* the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++ still holds changes *4* and *5*  
  *And* the saved graph holds log position *5*
