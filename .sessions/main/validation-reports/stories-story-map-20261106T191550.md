# Validate

Take the persona of a **critical judge** — do not edit the artifact.

1. Read the appropriate practice and fidelity level guidlines and rules. Scope judgment to artifacts passed into context.
2. Use each **practice** as the rubric — report Pass or Fail per named practice fidelity and named rule with brief evidence. There is no third verdict: a rule that is only partly met is a Fail, because a softer verdict lets a broken rule through review.
3. When **paths** names the files being edited, the graph is built from just those files as they are now, and its rules run on them. Pass the files you wrote, not the whole tree. Without **paths**, when **graph** is `true`, read the workspace's saved graph (`.context/graph.json`, written by `graph_load_working_copy`); when it is a path (or list of paths), read that `graph_return_nodes` JSON or saved graph. Append a **Graph rule validation** report for each guidance's practice. Each rule is one section: heading, rule text, any graph hits (**[graph rule]**), then the AI judgment prompt for that rule.
4. Collection validate on graph-backed practices reads the working copy and reports each rule hit. A single base Rule is instruction text only.
5. Do not fix. Report failures for fixing, then add your judgment for each rule to the report this action saved, so the board links to the whole result. It names the report's path at the end of its reply.
6. Append the judgment to the end of the saved report in exactly this shape. The session board parses it, lists each finding beside the graph's hits, opens the finding's file at its line, and sends a Fix back, so a finding in any other shape is lost:

   ```markdown
   ## Judgment — `harness/kanban/.context/story-map.md`

   ### `rule-slug` — Fail
   - story-map.md:86 `Archive Ticket`: what breaks the rule, and why.

   ### `other-rule-slug` — Fail
   - story-map.md:148 `Send Sketch Iterate Or Document`: what breaks the rule, and why.
   ```

   - **One `## Judgment — ` section per judged file,** with an em dash, and the file in backticks as a path from the project's root, the way the session names paths. Never an absolute path or another checkout's path, because the board opens the file in this project and cannot open one anywhere else.
   - **One `### ` heading per rule that fails:** the rule slug in backticks, an em dash, then `Fail`. Leave passing rules out of these headings; a table or a Passes paragraph after the judgment may list them.
   - **One bullet per finding,** opening with the judged file's name, a colon, and one line number (`story-map.md:86`), then a space and what breaks the rule. A finding that spans lines takes its first line, and a finding at two places is two bullets, because the board opens each finding at one line.


Judge only the checked format's files (markdown: C:/dev/abd-context-driven-delivery/.context/story-map.md). The other formats mirror them, so judging those too reports every finding twice.

# Graph rule validation

**Generated:** 2026-11-06 19:15:50 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\edited-graph.json`

## Summary

**Total graph violations:** 5
**Rules with graph hits:** 1
**AI rules in scope:** 11

## Rules

Each rule shows its guidance text, any graph scanner hits (`**[graph rule]**`), then the AI judgment prompt.

### `vocabulary-traces-to-domain-source`

Use terms from the domain language and model when they exist, because one shared definition keeps Stories, examples, and code consistent.

Evaluate the current context against this rule (vocabulary-traces-to-domain-source):

### `read-all-source-context-in-full`

Before fixing the hierarchy or asking a question about an interaction between systems, read every referenced source that informs the decision, including the owning segment, module context, session records, related Story context, build order, code, recorded observations, and relevant run logs. Name the source and location that supports each important interaction, because titles and search results do not explain behaviour.

Evaluate the current context against this rule (read-all-source-context-in-full):

### `do-not-invent-requirements`

Write only behaviour described by a source or explicitly requested by the user. Add a system-to-system interaction only when a named caller invokes it or a source requires it, because an assumed interaction becomes unrequested architecture, Scenarios, and tests.

Evaluate the current context against this rule (do-not-invent-requirements):

### `verb-noun-format`

Name every Epic, Sub-Epic, and Story with a base-form verb and noun. Epics and Sub-Epics name goals rather than an actor's activity or a supporting system call, because grammar alone does not preserve the right level of abstraction.

**Graph violations:** 5

- [X] **ERROR** **[graph rule]** - [harness/.context/story-map.drawio](C:\dev\abd-context-driven-delivery\harness\.context\story-map.drawio#L2): SubEpic `Run Lifecycle Actions`: SubEpic 'Run Lifecycle Actions': name should start with a verb (got generic-verb).
- [X] **ERROR** **[graph rule]** - [harness/.context/story-map.drawio](C:\dev\abd-context-driven-delivery\harness\.context\story-map.drawio#L2): Story `Partition Context Guidance`: Story 'Partition Context Guidance': name should start with a verb (got nominalisation).
- [X] **ERROR** **[graph rule]** - [harness/.context/story-map.drawio](C:\dev\abd-context-driven-delivery\harness\.context\story-map.drawio#L2): Story `Document Context Guidance`: Story 'Document Context Guidance': name should start with a verb (got nominalisation).
- [X] **ERROR** **[graph rule]** - [harness/.context/story-map.md](C:\dev\abd-context-driven-delivery\harness\.context\story-map.md#L76): Story `Partition Context Guidance`: Story 'Partition Context Guidance': name should start with a verb (got nominalisation).
- [X] **ERROR** **[graph rule]** - [harness/.context/story-map.md](C:\dev\abd-context-driven-delivery\harness\.context\story-map.md#L82): Story `Document Context Guidance`: Story 'Document Context Guidance': name should start with a verb (got nominalisation).

Evaluate the current context against this rule (verb-noun-format):

### `story-name-captures-system-mechanic`

At Story level, use a verb that names the operation and a noun that names the record or concept it acts on. Replace vague names such as `Handle Request`, `Process Data`, or `Manage Record`, because they hide what the system does.

Evaluate the current context against this rule (story-name-captures-system-mechanic):

### `four-to-nine-children`

Keep 4-9 direct children on an epic or sub-epic, and restructure at 3 or fewer or 10 or more, because readers cannot reason easily about shallow chains or crowded nodes. Do not apply this band to the scenarios under a story.

Evaluate the current context against this rule (four-to-nine-children):

### `story-scenarios-one-to-four`

A story holds at most 7 code scenarios. More than 7 and the story is huge — split it, because one story should be one interaction a reader can test in a few examples. A story with no scenarios passes: its scenarios are simply not written yet.

Evaluate the current context against this rule (story-scenarios-one-to-four):

### `branch-on-mechanical-uniqueness`

Create separate Stories for distinct mechanics and use Scenarios or examples when several source entries share one mechanic, because one Story per source entry duplicates behaviour while one Story for different mechanics hides work.

Evaluate the current context against this rule (branch-on-mechanical-uniqueness):

### `right-size-story-nodes`

Put one observable interaction at one system boundary in each Story. Keep the caller's request, response, and translation together; give the callee its own boundary Story; keep display-only and forwarding-only work as outcomes, because splitting every internal call or interface step obscures the interaction being tested.

Evaluate the current context against this rule (right-size-story-nodes):

### `behaviours-not-one-time-tasks`

Use Stories for repeatable stakeholder or system interactions that can be expressed as GWT more than once. Keep one-time renames, migrations, and repository changes in plans or tasks, because completed maintenance is not recurring product behaviour.

Evaluate the current context against this rule (behaviours-not-one-time-tasks):

### `story-map-links-to-markdown`

Link every Epic, Sub-Epic, and Story on the map to its entry in `story-map.md`, and link a Story to its own markdown file when one exists. Anchor an entry link at the node's heading (`story-map.md#e-get-sim`); in drawio, put the link on the cell's `link`. Never indent a heading: write each at column 0 and let the `#` count carry the depth. Write plain text when the target file does not exist, because a reader should move from a map node to the behaviour it names without searching, and a link to a missing file misleads.

Evaluate the current context against this rule (story-map-links-to-markdown):

## Judgment — `harness/.context/story-map.md`

### `verb-noun-format` — Fail
- story-map.md:76 `Partition Context Guidance`: the graph scanner reads Partition as a noun; it is the base-form verb and the Partition action's own name, so this hit is a scanner false positive, but it is reported as the scanner gave it. Already in the framework epics before this change.
- story-map.md:82 `Document Context Guidance`: the same false positive for the Document action. Already in the framework epics.
- story-map.md:69 `Run Lifecycle Actions`: Run is a generic verb that names no goal. Already in the framework epics.

### `do-not-invent-requirements` — Fail
- story-map.md:100 `Display Server Health Mark`: the Requested line places the mark on the board header; the person asked for parity, not a placement.
- story-map.md:110 `Reconnect CDD Server`: the Requested line places Reconnect on the not-connected band.
- story-map.md:120 `Update Board And CDD`: the Requested line places Update in the server health panel.
- story-map.md:191 `Display Latest Handoff`: the Requested line puts the handoff on the session card.
- story-map.md:201 `Mark Ticket Done In Stage`: the Requested line has the stage icons set In progress or Done.
- story-map.md:284 `Choose Ticket Practices`: the Requested line puts the choice on the session card.
- story-map.md:303 `Open Help`: the Requested line has the fidelity names open help.
- story-map.md:350 `Fix Report Violations`: the Requested line puts Fix on the report tab.

### `story-map-links-to-markdown` — Fail
- story-map.md:124 `Open Board`: in story-map.drawio every story cell links to its story-map.md entry, while stories with their own `_story.test.md` file must link to that file; the same holds for each board story with a file.

Passes: `vocabulary-traces-to-domain-source`, `read-all-source-context-in-full`, `story-name-captures-system-mechanic`, `four-to-nine-children`, `story-scenarios-one-to-four`, `branch-on-mechanical-uniqueness`, `right-size-story-nodes`, `behaviours-not-one-time-tasks`.
