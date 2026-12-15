## Story: Write Node Edit To Whiteboard

### Domain terms

- ++[Persistent Node](../../../../harness/graph/.context/change-log-persistence-model.md#persistentnode--modelnode)++ — the base node every practice's node class extends; each base edit keeps its change in the log, saves the node in the graph's JSON, and writes its own lines in every active format
- ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++ — the session's JSONL record of every edit not yet held by the saved graph and every active format, `change-log.jsonl` in the session folder, never committed
- ++[Failed Write](../../../../harness/graph/.context/change-log-persistence-model.md#failedwrite)++ — a change a node could not write in one format: the change, the format, the file and the error

### Evidence

| Source | Note |
|--------|------|
| `.sessions/main/plan-change-log-persistence.md` | the plan, its decisions of 2026-12-08 and its increments |
| `harness/graph/.context/change-log-persistence-model.md` | the approved object model: *PersistentNode*, *ChangeLog*, *NodeChange*, `Graph.active_formats`, `graph.synch` |
| commits `4d85fa9fb`, `9a45ce037`, `d2f166d87` | Observed for Stories markdown and the Story UI; every other practice and format is Intended |

---

## Behaviors

#### Scenario Outline: Each practice writes its node's edit on the node's own lines in its whiteboard file

*Given* the whiteboard format is active for the {practice} practice  
  *And* `{file}` holds the {node} on its own lines

```realization
// the whiteboard format is active
graph.active_formats = ["whiteboard"]
```

*When* the **Agent** renames the {node} through its node tool

```realization
node.persist(change)
  -> node.write_in("whiteboard", change)
    -> NodeLines.write_over(lines)
    -> log.passed("whiteboard", change.position)
```

*Then* `{file}` holds the new name on the {node}'s own lines  
  *And* every other line of `{file}` is as it was  
  *And* the whiteboard format has passed the rename in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++

#### Examples

| practice | node | file |
|----------|------|------|
| Stories | story *Add Book* | `.context/story-map.whiteboard` |
| Clean Engineering | class *ChangeLog* | `harness/graph/.context/change-log-persistence-model.whiteboard` |
| DDD | aggregate *Order* | `.context/domain-model.whiteboard` |
| DDD | bounded context *Ordering* | `.context/bounded-context-map.whiteboard` |
| DDD | aggregate *Order* | `.context/bounded-context-map.whiteboard` |
| UX | screen *Story Map* | `.context/information-architecture.whiteboard` |

#### Scenario Outline: Each practice draws its added node in its whiteboard file

*Given* the whiteboard format is active for the {practice} practice  
*When* the **Agent** adds the {node} after the {holder} through the {holder}'s node tool  
*Then* `{file}` draws the {node} in a card of its own, every card drawn before where it was  
  *And* the whiteboard format has passed the addition in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++

#### Examples

| practice | holder | node | file |
|----------|--------|------|------|
| Clean Engineering | class *ChangeLog* | class *ChangeEntry* | `harness/graph/.context/change-log-persistence-model.whiteboard` |

#### Scenario Outline: Each practice writes a fact of its node on its node's card in its whiteboard file

*Given* the whiteboard format is active for the {practice} practice  
*When* the **Agent** marks the {node} with the {fact} through its node tool  
*Then* the card of the {node} in `{file}` shows the {fact}, every other card as it was  
  *And* the whiteboard format has passed the fact in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++

#### Examples

| practice | fact | node | file |
|----------|------|------|------|
| Clean Engineering | stereotype *Value Object* | class *NodeChange* | `harness/graph/.context/change-log-persistence-model.whiteboard` |
| Stories | kind *system* | story *Add Book* | `.context/story-map.whiteboard` |
| Stories | actor *Clerk* | story *Add Book* | `.context/story-map.whiteboard` |

#### Scenario Outline: A class's member edit is drawn again on its whiteboard file from the class the graph holds

*Given* the whiteboard format is active for the Clean Engineering practice's model  
  *And* `harness/graph/.context/change-log-persistence-model.md` holds the class *ChangeLog* with its {member} `{declaration}`, which `{file}` draws

*When* the **Agent** {edit} the {member} `{declaration}` of the class *ChangeLog* through its node tool

*Then* the card of the class *ChangeLog* in `{file}` lists its members {result}  
  *And* the board's elements are those the class model now in its file draws, in its order  
  *And* the whiteboard format has passed the edit in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++

#### Examples

| edit | member | declaration | result | file |
|------|--------|-------------|--------|------|
| takes off | operation | `append(change: NodeChange): NodeChange` | without `append` | `harness/graph/.context/change-log-persistence-model.whiteboard` |
| renames to `add` | operation | `append(change: NodeChange): NodeChange` | holding `add(change: NodeChange): NodeChange` | `harness/graph/.context/change-log-persistence-model.whiteboard` |

#### Scenario Outline: Each practice takes its removed node off its whiteboard file

*Given* the whiteboard format is active for the {practice} practice  
  *And* `{file}` draws the {node}  
*When* the **Agent** removes the {node} through its node tool  
*Then* `{file}` no longer draws the {node}, nor anything drawn inside it or joining it, every other line as it was  
  *And* the whiteboard format has passed the removal in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++

#### Examples

| practice | node | file |
|----------|------|------|
| Clean Engineering | class *NodeChange* | `harness/graph/.context/change-log-persistence-model.whiteboard` |
| DDD | aggregate *Order* | `.context/domain-model.whiteboard` |

#### Scenario Outline: A board that does not draw what an edit changes is left as it was

*Given* the whiteboard format is active for the {practice} practice  
*When* the **Agent** {edit} the {node} through its node tool  
*Then* `{file}` is as it was, since a board keeps no order of a model's nodes and draws no description  
  *And* the whiteboard format has passed the edit in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++

#### Examples

| practice | edit | node | file |
|----------|------|------|------|
| Clean Engineering | moves before | class *NodeChange* | `harness/graph/.context/change-log-persistence-model.whiteboard` |
| DDD | edits the description of | aggregate *Order* | `.context/domain-model.whiteboard` |

#### Scenario Outline: A node read from its code is drawn on the board of the model that holds it

*Given* the whiteboard format is active for the {practice} practice's model, and its code format for its {code fidelity}  
  *And* `{file}` holds the {node} its code declares  
*When* the **Agent** renames the {node} through its node tool  
*Then* `{file}` holds the new name on the {node}'s own lines  
  *And* the whiteboard format has passed the rename in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++

#### Examples

| practice | node | code fidelity | file |
|----------|------|---------------|------|
| Clean Engineering | class *ChangeLog* | code | `harness/graph/.context/change-log-persistence-model.whiteboard` |

#### Scenario: A practice that cannot write whiteboard yet fails loudly and keeps the change

*Given* the whiteboard format is active for a practice whose nodes cannot yet write their whiteboard lines  
*When* the **Agent** renames one of its nodes  
*Then* the chat is sent a ++[Failed Write](../../../../harness/graph/.context/change-log-persistence-model.md#failedwrite)++ naming the rename, the whiteboard format and the file  
  *And* the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++ keeps the rename until the whiteboard format passes it
