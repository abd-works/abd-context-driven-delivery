## Story: Switch Format On And Synch It

### Domain terms

- ++[Graph](../../../../harness/graph/.context/change-log-persistence-model.md#graph)++ — the session's knowledge graph, which loads from its saved graph, answers its active formats, and synchs them
- ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++ — the session's JSONL record of every edit not yet held by the saved graph and every active format, `change-log.jsonl` in the session folder, never committed

### Evidence

| Source | Note |
|--------|------|
| `.sessions/main/plan-change-log-persistence.md` | the plan, its decisions of 2026-12-08 and its increments |
| `harness/graph/.context/change-log-persistence-model.md` | the approved object model: *PersistentNode*, *ChangeLog*, *NodeChange*, `Graph.active_formats`, `graph.synch` |
| commits `4d85fa9fb`, `9a45ce037`, `d2f166d87` | Observed for Stories markdown and the Story UI; every other practice and format is Intended |

---

## Behaviors

#### Scenario: Switching a format on writes every change it missed

*Given* the drawio format is off for the story map  
  *And* the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++ holds *2* changes the drawio format has not passed

```realization
// the drawio format is off and 2 changes behind
graph.active_formats = ["markdown"]
```

*When* the **Person** switches the drawio format on in the Story UI

```realization
graph.active_formats = ["markdown", "drawio"]
  -> graph.synch()
```

*Then* `.context/story-map.drawio` holds both changes  
  *And* the drawio badge shows caught up

#### Scenario Outline: Each format's badge shows how far it has written

*Given* the {format} format is {state}  
*When* the **Person** opens the story map in the Story UI  
*Then* the {format} badge is {colour} and shows {count}

#### Examples

| format | state | colour | count |
|--------|-------|--------|-------|
| markdown | active and caught up | green | no count |
| drawio | active and 2 changes behind | yellow | *2* |
| whiteboard | off and 3 changes behind | grey | *3* |
| markdown | active, its last write failed | red | the reason, in its tooltip |

#### Scenario: Switching a caught-up format off keeps its place in the log

*Given* the drawio format is active and caught up  
*When* the **Person** switches the drawio format off  
  *And* the **Person** renames *Add Book* to *Add One Book*  
*Then* the drawio badge is grey and shows *1*  
  *But* `.context/story-map.drawio` is not written

#### Scenario: A synch that fails leaves the format red with its reason

*Given* the drawio format is off and *2* changes behind  
  *And* `.context/story-map.drawio` cannot be written  
*When* the **Person** switches the drawio format on  
*Then* the drawio badge is red, its tooltip naming the error  
  *And* the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++ keeps both changes
