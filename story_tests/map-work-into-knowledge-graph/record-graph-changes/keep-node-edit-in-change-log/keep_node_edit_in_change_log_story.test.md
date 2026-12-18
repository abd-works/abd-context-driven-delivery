## Story: Keep Node Edit In Change Log

### Domain terms

- ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++ — the session's JSONL record of every edit not yet held by the saved graph and every active format, `change-log.jsonl` in the session folder, never committed
- ++[Node Change](../../../../harness/graph/.context/change-log-persistence-model.md#nodechange)++ — one edit as the node tool that made it was called: its position in the log, the node path, the operation with its arguments, and where it came from
- ++[Persistent Node](../../../../harness/graph/.context/change-log-persistence-model.md#persistentnode--modelnode)++ — the base node every practice's node class extends; each base edit keeps its change in the log, saves the node in the graph's JSON, and writes its own lines in every active format

### Evidence

| Source | Note |
|--------|------|
| `.sessions/main/plan-change-log-persistence.md` | the plan, its decisions of 2026-12-08 and its increments |
| `harness/graph/.context/change-log-persistence-model.md` | the approved object model: *PersistentNode*, *ChangeLog*, *NodeChange*, `Graph.active_formats`, `graph.synch` |
| commits `4d85fa9fb`, `9a45ce037`, `d2f166d87` | Observed for Stories markdown and the Story UI; every other practice and format is Intended |

---

## Behaviors

#### Scenario: A rename is kept in the change log before the story map answers

*Given* the ++story map++ holds the story *Add Book*  
  *And* the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++ holds *4* changes

```realization
// the story map holds the story Add Book
story = graph.node("sell-books/fill-cart/add-book")
// the Change Log holds 4 changes
log = graph.changes
```

*When* the **Person** renames *Add Book* to *Add One Book* in the Story UI

```realization
change = new NodeChange(5, story.read_path, "rename", {name: "Add One Book"}, UI)
story.persist(change)
  -> log.append(change)
  -> story._write_json()
  -> story._write_formats(change)
```

*Then* the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++ holds the rename as change *5*, made from the *UI*  
  *And* the ++story map++ answers with the story *Add One Book* at once  
  *And* the graph's saved JSON holds *Add One Book* once it is next saved

#### Scenario Outline: Every practice keeps its node's edit in the change log

*Given* the {practice} practice holds the {node}  
*When* the **Agent** renames the {node} through its node tool  
*Then* the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++ holds the rename of the {node} as its last change  
  *And* the {practice} practice answers with the renamed {node}

#### Examples

| practice | node | file |
|----------|------|------|
| Stories | story *Add Book* | `.context/story-map.md` |
| Clean Engineering | class *ChangeLog* | `harness/graph/.context/change-log-persistence-model.md` |
| DDD | aggregate *Order* | `.context/domain-model.md` |
| UX | screen *Story Map* | `.context/ux-map.md` |
| BDD | spec *change log* | `.context/bdd-behavior.md` |

#### Scenario Outline: A single node edit answers the person before its drawings are drawn

*Given* the {practice} practice holds the {node} in a project the size of this repository's story map, with markdown, drawio, whiteboard and code active; the person waits for the markdown and code files the edit writes, never for a drawing  
*When* the **Person** renames the {node} from the {view}  
*Then* the {view} shows the renamed {node} (target: speed at most 1 s on dataset cdd-stories-every-practice)  
  *And* the change log holds the rename before the {view} answers, the record a load replays on top of the graph's saved JSON  
  *And* each markdown and code file holds the rename before the {view} answers, and the drawings are drawn after it, each format's chip in the guidance panel showing a count until its format holds the rename

#### Examples

| practice | node | view |
|----------|------|------|
| Stories | story *Add Book* | Story editor |
| Stories | step *the cart holds one book* | Story editor |
| Clean Engineering | class *ChangeLog* | chat's node tool |
| DDD | aggregate *Order* | chat's node tool |
| UX | screen *Story Map* | chat's node tool |
| BDD | spec *change log* | chat's node tool |

#### Scenario: An edit the change log cannot keep is refused and changes nothing

*Given* the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++ file `.sessions/main/change-log.jsonl` cannot be written  
*When* the **Person** renames *Add Book* to *Add One Book*  
*Then* the rename is refused, naming the change log file and the error  
  *But* the ++story map++ still holds *Add Book*  
  *And* no format's file is written

#### Scenario: A batch of 5 node edits is answered with its files written

*Given* a project the size of this repository holds a scenarios file of 250 nodes and the story test code of its scenarios, with its drawings off  
*When* the **Agent** changes 5 steps of that scenarios file in one batch  
*Then* the answer names the place of each of the 5 edits in the change log and the files written (target: speed at most 1 s on dataset cdd-stories-250-node-scenarios-file)  
  *And* the scenarios file and its story test code hold the 5 changed steps

#### Scenario: A batch of 20 node edits is answered with its files written

*Given* a project the size of this repository holds a scenarios file of 250 nodes and the story test code of its scenarios, with its drawings off  
*When* the **Agent** changes 20 steps of that scenarios file in one batch  
*Then* the answer names the place of each of the 20 edits in the change log and the files written (target: speed at most 3 s on dataset cdd-stories-250-node-scenarios-file)  
  *And* the scenarios file and its story test code hold the 20 changed steps

#### Scenario: A batch of 50 node edits is answered with its files written

*Given* a project the size of this repository holds a scenarios file of 250 nodes and the story test code of its scenarios, with its drawings off  
*When* the **Agent** changes 50 steps of that scenarios file in one batch  
*Then* the answer names the place of each of the 50 edits in the change log and the files written (target: speed at most 5 s on dataset cdd-stories-250-node-scenarios-file)  
  *And* the scenarios file and its story test code hold the 50 changed steps

#### Scenario: An edit waiting behind a scenarios file changed by hand is written by a synch

*Given* a project the size of this repository holds a scenarios file of 250 nodes changed by hand, and one edit of a step in it waits to be written  
*When* the **Agent** synchs that scenarios file  
*Then* the scenarios file holds the waiting edit and the change made by hand (target: speed at most 5 s on dataset cdd-stories-250-node-scenarios-file)

#### Scenario: An edit waiting behind the story map changed by hand is written by a synch

*Given* a project the size of this repository holds a story map changed by hand, and one edit of a story on it waits to be written  
*When* the **Agent** synchs the story map  
*Then* the story map holds the waiting edit and the change made by hand (target: speed at most 2 s on dataset cdd-story-map)

#### Scenario: A discard in one format lets a hand-changed file that holds the edit stop waiting

*Given* the Change Log holds an edit that waits for a code file someone changed by hand where the edit wrote, writing the edit's words there too  
*When* the Agent discards the edit in that code file's format alone  
*Then* the code file stops waiting, as the hand left it, and the answer names it  
  *And* the answer names the other code files that waited with it, which the next synch writes

#### Scenario: A discard in one format refuses a hand-changed file that lacks the edit

*Given* the Change Log holds an edit that waits for a code file someone changed by hand where the edit wrote, without the edit's words, or took away  
*When* the Agent discards the edit in that code file's format alone  
*Then* the discard is refused, naming the code file and telling the Agent to put the edit's words there or discard the edit in every format  
  *And* the code file still waits for the edit, so no edit is lost without a word

#### Scenario: A file changed outside the session that holds the edit does not wait for it

*Given* someone changed a story test by hand where an edit writes, writing the edit's steps there with bodies of their own  
*When* the Agent makes the edit through its node tool  
*Then* the story test waits for nothing, as the hand left it, and nobody is told it lost the edit

#### Scenario: A file that only looks like it holds the edit still waits for it

*Given* someone changed a story test by hand where an edit writes, leaving the edit's words only scattered over other lines, or only its closing brackets  
*When* the Agent makes the edit through its node tool  
*Then* the story test waits for the edit, and the chat is told the file lacks it

#### Scenario: A hand edit that took away lines the edit kept is told as a conflict

*Given* someone changed a story test by hand where an edit writes, writing the edit's steps there but taking out a step the edit kept  
*When* the Agent makes the edit through its node tool  
*Then* the story test waits for the edit, and the chat is told the hand edit changed the same lines

#### Scenario: An edit whose line was commented out or changed in its punctuation still waits for it

*Given* someone changed a code file by hand where an edit writes, leaving the edit's new line only in a comment, after a call as in foo()  # x = 1, inside a longer line, such as return x + 1 for return x, or with its signs or brackets changed, such as x = 1 for x = -1 or abc for a*b*c  
*When* the Agent makes the edit through its node tool  
*Then* the code file waits for the edit, and the chat is told the file lacks it

#### Scenario: An edit that only moved lines stops waiting once the file has them in the new order

*Given* an edit that only moved lines, or only added or took away blank lines, waits behind a file changed outside the session  
*When* the file is read again with the moved lines in the order the edit put them  
*Then* the file waits for nothing, and a file that still has them in the old order keeps waiting

#### Scenario: A node edit made just after another is answered without waiting for the drawings of the one before

*Given* the **Person** has just renamed story *Add Book* in a project the size of this repository's story map, with markdown, drawio, whiteboard and code active, and the drawings of that rename are still to be drawn  
*When* the **Person** names story *Add Book* back at once from the Story editor  
*Then* the Story editor shows story *Add Book* under its first name (target: speed at most 1 s on dataset cdd-stories-every-practice)  
  *And* the drawings of both renames are drawn after the second answer, in the order the renames were made

#### Scenario: An edit of a file changed by hand on other lines keeps the hand edit and is written on top of it

*Given* someone wrote a method body by hand in a class's code, and a step body in a story test, after the graph read them  
*When* the Agent adds a member to the class through ooad-class.new_member, named by its card and by its code, and a step to the scenario through scenario.new_step, without a graph.synch first  
*Then* each edit is answered, refusing nothing and telling the chat no hand edit  
  *And* the class's code and the story test hold what was written by hand and what each edit wrote

#### Scenario: A step logged before a Then was chained as an And is written in the story test as its scenarios file holds it

*Given* a scenario's Python story test waits on a step added from the change log, a Then after the scenario's Then, kept from before a Then after a Then was chained as an And, and the scenarios file holds it as a Then of its own  
*When* the **Agent** synchs the scenarios file  
*Then* the story test writes the step as a Then of its own, as the scenarios file holds it, and the synch names no story test left unwritten
