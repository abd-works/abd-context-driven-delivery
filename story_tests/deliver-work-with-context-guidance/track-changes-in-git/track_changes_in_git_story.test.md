---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Track Changes In Git

Map: [story-map.md](../../../.context/story-map.md#e-track-changes-in-git). Model: [repo-model.md](../../../space/repo/.context/repo-model.md), [session-model.md](../../../space/session/.context/session-model.md).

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

*Then* the branch has one new commit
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
