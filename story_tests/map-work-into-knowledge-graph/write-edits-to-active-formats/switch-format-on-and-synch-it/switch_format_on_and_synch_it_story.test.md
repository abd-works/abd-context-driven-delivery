## Story: Switch Format On And Synch It

### Domain terms

- ++[Graph](../../../../harness/graph/.context/change-log-persistence-model.md#graph)++ — the session's knowledge graph, which loads from its saved graph, answers its active formats, and synchs them
- ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++ — the session's JSONL record of every edit not yet held by the saved graph and every active format, `change-log.jsonl` in the session folder, never committed
- ++[Hand Edit](../../../../harness/graph/.context/change-log-persistence-model.md#handedit-value-object)++ — a change someone made to a format's file outside the tools, found when the kept text of the file no longer matches it

### Evidence

| Source | Note |
|--------|------|
| `.sessions/main/plan-change-log-persistence.md` | the plan, its decisions of 2026-12-08 and its increments |
| `harness/graph/.context/change-log-persistence-model.md` | the approved object model: *PersistentNode*, *ChangeLog*, *NodeChange*, `Graph.active_formats`, `graph.synch` |
| commits `4d85fa9fb`, `9a45ce037`, `d2f166d87` | Observed for Stories markdown and the Story UI; every other practice and format is Intended |
| commit `db6a10701` | Observed in the browser 2026-12-12: an edit on a file changed by hand is made on top of the hand edit; only one that conflicts with it waits, its badge red |
| card `02de9f06659d` | Observed in the browser 2026-12-13: the status said *saved* for a rename waiting behind a hand edit, and a red badge clicked before the name was put back said only that no node was found and stayed red once it was |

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

#### Scenario: An edit made after a hand edit keeps both and leaves the badge green

*Given* the markdown format is active and caught up  
  *And* someone added the line *a note the person wrote by hand* to `.context/story-map.md`, a ++[Hand Edit](../../../../harness/graph/.context/change-log-persistence-model.md#handedit-value-object)++

```realization
// someone added a line to the story map by hand
texts.of(story_map_file)
```

*When* the **Person** adds the story *Retire Old Boards* in the Story UI

```realization
epic.persist(change)
  -> epic.write_in("markdown", change)
    -> graph.refresh([story_map_file])
    -> NodeLines.write_over(lines)
```

*Then* `.context/story-map.md` holds the story *Retire Old Boards*  
  *And* `.context/story-map.md` still holds *a note the person wrote by hand*  
  *And* the markdown badge is green and shows no count  
  *And* the **Person** is not asked to keep or overwrite the ++[Hand Edit](../../../../harness/graph/.context/change-log-persistence-model.md#handedit-value-object)++

#### Scenario: An edit that conflicts with a hand edit waits and turns the badge red

*Given* the markdown format is active and caught up  
  *And* someone renamed *Register Agent Operations* to *Register Agent Operations By Hand* in `.context/story-map.md`, a ++[Hand Edit](../../../../harness/graph/.context/change-log-persistence-model.md#handedit-value-object)++

```realization
// someone renamed the story on the story map by hand
texts.of(story_map_file)
```

*When* the **Person** renames *Register Agent Operations* to *Register Operations Of An Agent* in the Story UI

```realization
story.persist(change)
  -> story.write_in("markdown", change)
    -> graph.refresh([story_map_file])
```

*Then* the markdown badge is red and shows *1*, its tooltip saying the file was changed by hand  
  *And* the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++ keeps the rename  
  *And* `.context/story-map.md` is left as the ++[Hand Edit](../../../../harness/graph/.context/change-log-persistence-model.md#handedit-value-object)++ wrote it  
  *And* the **Person** is not asked to keep or overwrite the ++[Hand Edit](../../../../harness/graph/.context/change-log-persistence-model.md#handedit-value-object)++  
  *And* the status says the edit waits in the change log and to click its format's badge to write it, never that it is saved

#### Scenario: Synching from a red badge while the conflict is still there keeps it red and says how to clear it

*Given* the markdown badge is red, the rename of *Register Agent Operations* to *Register Operations Of An Agent* waiting behind a ++[Hand Edit](../../../../harness/graph/.context/change-log-persistence-model.md#handedit-value-object)++ that renamed the story *Register Agent Operations By Hand*  
*When* the **Person** clicks the markdown badge

```realization
graph.synch()
  -> graph.node_changed_by(change)
```

*Then* the markdown badge is still red and shows *1*  
  *And* its tooltip says `.context/story-map.md` was changed by hand and no longer holds *Register Agent Operations*, and that putting that name back in the file writes the rename  
  *And* the status says the edit waits in the change log

#### Scenario: Synching from a red badge writes the edit once the conflict is gone

*Given* the markdown badge is red, the rename of *Register Agent Operations* to *Register Operations Of An Agent* waiting behind a ++[Hand Edit](../../../../harness/graph/.context/change-log-persistence-model.md#handedit-value-object)++  
  *And* someone put the name *Register Agent Operations* back in `.context/story-map.md` by hand and added the line *a second note the person wrote by hand*  
*When* the **Person** clicks the markdown badge

```realization
graph.synch()
  -> graph.refresh([story_map_file])
  -> story.write_in("markdown", change)
```

*Then* `.context/story-map.md` holds *Register Operations Of An Agent*  
  *And* `.context/story-map.md` still holds *a second note the person wrote by hand*  
  *And* the markdown badge is green and shows no count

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
