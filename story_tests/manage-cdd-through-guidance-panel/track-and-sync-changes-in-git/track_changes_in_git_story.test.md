---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Track Changes In Git

Map: [story-map.md](../../../.context/story-map.md#e-track-and-sync-changes-in-git). Model: [repo-model.md](../../../space/repo/.context/repo-model.md), [session-model.md](../../../space/session/.context/session-model.md).

Git is the one record of change. Each accepted pass, each single-turn action and each correction is one commit, its message ending with its change record as trailers, so an agent can read later which chats and tools changed which lines, and `git revert` undoes a pass whole.

### Domain terms

- [session](../../../space/session/.context/session-model.md#session): the work a chat does on a branch; it commits a pass with `session.commit_pass`, which finds the pass's chats, tools and files from its log.
- change record: the trailers a pass's commit carries: `Cdd-Chat`, `Cdd-Tool`, `Cdd-Action`, `Cdd-Change` (a file and its changed line range), `Cdd-Correction` and `Cdd-Corrects`.
- [working tree](../../../space/repo/.context/repo-model.md#workingtree): the checkout's files as they are now; it says which line ranges of a file changed since the last commit, and commits the files it is given.

### Evidence

| Source | Note |
|--------|------|
| The person, 2026-12-09 | "track the change in git; paths to context files, chat id and line number; cdd tools used; that way later on an agent can analyze, its easy to revert a change" |
| The person, 2026-12-09 | "but also needs to work for generate and other actions that aren't multi turn, and for when I say hey don't do that; do this" |
| The person, 2026-12-09 | "why do we need a correction log if we are putting it in git, shouldn't we choose one?"; git is kept, `corrections.log` goes |
| `.context/main-sketch.md`, Track Changes | the scenarios below, sketched and accepted |
| Canvas comment 8349d919, 2026-12-10 | "we dont have a commit viewer"; View Changes In Panel, as the existing Files app has a filter for changes and an icon showing their number; View Changes In every UI, the File Explorer turns changed files orange, the Content Viewer shows changes with a line to the left, "ALL viewers now need to show changes"; Push Change On Accept, the accepted change no longer appears and the repository has it |
| `panel/apps/guidance_panel/shared/files/file-bar.ts`, `file-marks.ts` | the Files app today: This session lists the files the branch changed and counts them; a changed file and the folders holding it show in orange; each changed line gets a mark in the margin, its replaced lines on hover |

---

## Story: Record Accepted Pass Changes In Its Commit

### Background

*Given* the sketch pass was made by the chat *95015c6b* with the tools *sketch.save_sketch* and *grill-context.write_grill_answer*
*And* it changed *.context/main-sketch.md* lines 57 to 80 and *.context/grill-answers.md* lines 210 to 214, uncommitted

#### Scenario: The accepted pass is one commit carrying its change record

*When* the Person accepts the pass

```realization
session.commit_pass("Increment 3 sketch accepted: linking panes")
  -> record = ChangeRecord(session.log.calls_since_last_commit())
  -> ranges = workingTree.changed_ranges(files)
  -> workingTree.commit(files, message + record.trailers)
```

*Then* the two files no longer show as changed in any pane, and the panel's Changes count drops by 2
*And* the branch has one new commit
*And* its message ends with *Cdd-Chat: 95015c6b*, *Cdd-Tool: sketch.save_sketch* and *Cdd-Tool: grill-context.write_grill_answer*
*And* with *Cdd-Change: .context/main-sketch.md:L57-L80* and *Cdd-Change: .context/grill-answers.md:L210-L214*

#### Scenario: The content viewer marks nothing once the pass is committed

*Given* the accepted pass is committed
*When* the Person opens *.context/main-sketch.md* in the Content Viewer

```realization
file = fileManager.file(".context/main-sketch.md")
changes = file.changes
```

*Then* no line is marked changed

#### Scenario: A bad pass is undone whole

*Given* the accepted pass is committed
*When* the Person reverts its commit with git

*Then* *.context/main-sketch.md* and *.context/grill-answers.md* are as they were before the pass
*And* the revert is a commit of its own

#### Scenario: An agent reads back what each pass changed

*Given* several accepted passes are committed
*When* an agent asks git which chats and tools changed *.context/main-sketch.md*

*Then* it reads each pass's chats, tools and changed line ranges from the commits' trailers

#### Scenario: Accepting a pass that changed nothing makes no commit

*Given* the pass's tool calls wrote nothing since the last commit
*When* the Person accepts the pass

```realization
session.commit_pass("nothing changed")
```

*Then* the branch has no new commit
*And* the Person is told the pass changed no file

## Story: Record Action Changes In Its Commit

#### Scenario: A single-turn action's pass is committed when the next action starts

*Given* generate stories-scenarios wrote *.context/story-map.md* lines 40 to 52 and left them uncommitted
*When* the Person runs render stories-story-map

```realization
session.commit_pass("generate stories-scenarios")
  -> record.action = "generate stories-scenarios"
  -> workingTree.commit(files, message + record.trailers)
```

*Then* the branch has a commit for the generate pass with *Cdd-Action: generate stories-scenarios* and *Cdd-Change: .context/story-map.md:L40-L52*
*And* the Content Viewer marks only the lines the render changes

## Story: Record Correction In Its Own Commit

#### Scenario: A correction is committed apart from the pass it corrects

*Given* generate wrote a story the Person did not ask for, uncommitted
*When* the Person says *don't add that story, split the one above instead*

```realization
passCommit = session.commit_pass("generate stories-story-map")
session.commit_pass("split the story", correction="don't add that story, split the one above instead")
  -> record.correction, record.corrects = passCommit
```

*Then* the branch has the generate pass as one commit
*And* the correction as the next, with *Cdd-Correction: don't add that story, split the one above instead* and *Cdd-Corrects* naming the pass's commit
*And* either commit can be reverted on its own
*But* no *corrections.log* is written

## Story: View Changes In Panel

### Background

*Given* the session *checkout-flow* changed *src/order.py* lines 12 to 14 and *.context/story-map.md* lines 40 to 52 since its last commit

#### Scenario: The panel counts the session's changed files

*When* the guidance panel shows the session *checkout-flow*
*Then* its Changes button shows *2*, the number of files changed since the last commit

#### Scenario: Show only the changes in every pane

*When* the Person presses Changes on the guidance panel
*Then* the File Explorer lists only *src/order.py* and *.context/story-map.md*
*And* the Story UI and the Story Explorer show only the stories whose lines changed
*And* the Changes button shows it is on  
  *And* the Knowledge Graph app shows only the nodes of the changed files

#### Scenario: Show everything again

*Given* the Person turned Changes on
*When* the Person presses Changes again
*Then* every pane shows all its content again

#### Scenario: The count follows each new change

*When* the chat writes *src/cart.py* lines 3 to 8
*Then* the Changes button shows *3*

## Story: View Changes In Every UI

### Background

*Given* the session *checkout-flow* changed *src/order.py* lines 12 to 14 and the story *Place Order* in *.context/story-map.md* since its last commit

#### Scenario: The File Explorer shows changed files in orange

*When* the File Explorer shows the folder *src*
*Then* *src/order.py* shows in orange
*And* the folder *src* shows in orange, as it holds a changed file
*And* *src/cart.py*, unchanged, shows as before

#### Scenario: The Content Viewer marks each changed line with a bar to its left

*When* the Person opens *src/order.py* in the Content Viewer
*Then* lines 12 to 14 show a bar on their left
*And* the lines they replaced show on hover over the bar

#### Scenario: The Story UI and the Story Explorer mark the changed story

*When* the Story UI and the Story Explorer show the epic *Sell Books*
*Then* the story *Place Order* shows the changed mark in both
*And* the stories beside it show none

#### Scenario: The Knowledge Graph app marks the changed nodes

*When* the Knowledge Graph app shows the story *Place Order* and the class *Order*
*Then* both nodes show the changed mark

## Story: Push Change On Accept

### Background

*Given* the session *checkout-flow* changed *src/order.py* lines 12 to 14 since its last commit
*And* the panel's Changes button shows *1*

#### Scenario: Accepting a change commits and pushes it

*When* the Person accepts the change
*Then* *src/order.py* no longer shows as changed in the File Explorer or the Content Viewer
*And* the Changes button shows *0*
*And* the branch *checkout-flow* on origin holds the change's commit

#### Scenario: Say why the push did not go

*Given* origin refuses the push, as the branch moved on there
*When* the Person accepts the change
*Then* the failure icon shows "The push of checkout-flow was refused" in red
*And* the change is committed on the branch, so it no longer shows as changed
*But* the branch on origin does not hold it yet
