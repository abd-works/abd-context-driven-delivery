# Filter All UIs By Rules And Violations > Toggle Rules And Violations

Walked by the AI (Refactor robot), 2026-12-19, live app at bafe5c964 (with Rules off the violation totals answer 0 and read nothing; a refresh leaves its code measures waiting until Rules is turned on), session graph-fixes, on this repository's own files, in a tab of its own. Found: Discovery and Implementation on; Stories, UX and CE on, DDD and BDD off; diagram Master, markdown On, code Off; All files; File Explorer on Folders; Rules and Cross-file off; Cdd tool on; every count 0. The window sync was File Explorer **Parent**, Knowledge Graph and Content Viewer Child, not Knowledge Graph the parent as the lead listed; left as found.

The page was hidden (browser pane in the background), so times were taken from MutationObserver timestamps on the practice chips' counts and the Content Viewer's callouts, which a throttled page still fires on time to within a second or so.

| Scenario | Step | Screenshot | Verdict | Reason |
|---|---|---|---|---|
| Turn Rules off so no rule is read or counted | Given the guidance panel shows Rules on and each practice's count | given-rules-off-tree-open.jpg, rules-on-counts-at-once-tree-kept.jpg, rules-on-ce-counted-after-172s.png | meets, slow | Rules pressed on at 06:00:13 with every count 0. Stories 9 and UX 1 showed at 0.3 s; CE stayed 0 until 171.7 s, then 807 (the first press also takes the code measures the refresh left waiting). The tree was neither redrawn nor moved: all 248 entries kept the attribute put on them before the press, the scroll stayed at 300, no `graph-trees` request followed the press, only `toggle-guidance` and `graph-violation-totals`. A second press on, later: every count back in 12.6 s (CE 874). |
| Turn Rules off so no rule is read or counted | When the Person turns Rules off | rules-off-counts-0-no-rules-on-nodes.jpg | meets | Counts 0 in 0.2 s for every practice. |
| Turn Rules off so no rule is read or counted | Then the session keeps Rules off, every count 0, no broken rule on a node | rules-off-counts-0-no-rules-on-nodes.jpg | meets | `toggle-guidance` answered `are_rules_counted` false; the tree showed no count (0 `tree-violation-total`, 0 rules entries, from 9 and 8 with Rules on); tree kept (248 entries marked, scroll 300). The File Explorer said "Filtering by the new selection…" for about 45 s after the press before its folders came back (known, card 9b39e3b56078). |
| Turn Rules off so no rule is read or counted | When the Person turns Rules on again; Then the counts and broken rules show as before | rules-on-again-counts-back-fe-filtering.jpg | meets | Stories 9, UX 1, CE 874 at 12.6 s (874 against 807 before: the measures taken in between added CE findings, not a change of the press). |
| A practice turned off leaves out the callouts into its files | Given / When the Person views the scenarios file with Clean Engineering off | specification-off-only-story-map-callout.png | meets, on this repository | Walked on `choose_panes_to_show_story.test.md` (links into the CE models panes-model.md, session-model.md, repo-model.md and guidance-panel-model.md). With Specification off the models' fidelity is off, and the Content Viewer showed one callout, into the story map. After Specification on (callouts in 25 to 57 s): panes-model 13, session-model 13, guidance-panel-model 28. CE off: panes-model and session-model callouts gone at 31.8 s. |
| A practice turned off leaves out the callouts into its files | Then the file carries no callout into CE's files | | fails in part | guidance-panel-model.md's 28 callouts stayed with CE off, while panes-model.md's and session-model.md's left. Neither file has front matter; both are CE class models of a module. With Specification off the page left guidance-panel-model out, but `session.file` with `follows_selection` held its 29 callouts. Looks like guidance-panel-model.md is read as a file no fidelity declares (scenario 2's case). Raised to the lead; not fixed here (space/session's file filter is in card 9b39e3b56078's area). |
| A practice turned off leaves out the callouts into its files | When the Person turns CE on again; Then the callouts return | ce-on-again-model-callouts-back.jpg | meets, very slow | panes-model 13 and session-model 13 back at 79.2 s. |
| A read that sends no filter holds every callout | When an agent reads the file following no selection | | meets | `session.file` without `follows_selection` on the same file: 85 callouts (guidance-panel-model 29, panes-model 24, session-model 20, repo-model 11, story-map 1); with it, while Specification was off: 30. One such call took 20.2 s, just after Specification was turned on. |
| A callout into a file no practice declares shows whatever is turned off | | | not walked | The fixture's notes/reading.md has no copy in this repository; guidance-panel-model.md above may be such a file by accident. Held by the story test. |
| A link to a heading not there, in a file left out, says nothing | | | not walked | No such link in this repository's files; held by the story test. |
| A link to a file not there says so whatever is turned off | | | not walked | Same; held by the story test. |
| A callout into a file outside the session's areas shows while its practice is on | | | not walked | Held by the story test. |
| Turning a fidelity's rules off and on again takes its violations out of every pane and back | When the Person turns the Stories story map's rules off in the guidance panel | | fails: not built, by the person's decision | The panel has no switch for a fidelity's rules: removed in 19ef24eaa on the person's word, 2026-12-17 ("i never asked for direct fidelity switches"). The scenario still asks for it. Discrepancy left for card 1b25acf4f1a8, not fixed. |
| Turning one rule off leaves the other rules of its fidelity shown | When the Person turns story-name-captures-system-mechanic off | | fails: not built, by the person's decision | Same: no switch for one rule. Card 1b25acf4f1a8. |
| Cross-file adds the rules that compare files | | | not walked | Cross-file reads the whole working copy of this repository; not pressed live. Held by the story test and the e2e spec. |

Put back after the walk: Specification off, Rules off, CE on; nothing else was pressed (checked: Discovery and Implementation; Stories, UX, CE on; diagram Master, markdown On, code Off).

## Slow calls seen

- First Rules press: CE's count 171.7 s (the waiting code measures).
- Specification on: the Content Viewer's callouts 25 to 57 s; `session.file` 20.2 s.
- CE off: callouts gone at 31.8 s. CE on: back at 79.2 s.
- File Explorer "Filtering by the new selection…" about 45 s after Rules off (card 9b39e3b56078).

## E2E spec to match this walk

`toggle-rules-and-violations.story.ui_e2e_spec.py` beside the story test keeps the walk of a practice turned off on checkout-flow, and adds Rules off and on: the counts go to 0 and back, no `graph-trees` request follows either press, and the entries opened before stay open. Not run: this checkout's `.claude/language-adapters` hold an old base.

The story test `toggle_rules_and_violations_story.test.py` holds the ten scenarios of the .md in one file; the old `story.shared.py` and `story.domain.spec.py` are gone.
