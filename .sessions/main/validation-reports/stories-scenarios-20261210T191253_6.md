# Graph rule validation

**Generated:** 2026-12-10 19:15:53 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\stories-scenarios-20261210T191253_6\graph.json`

**The session's graph also held, and practice-wide rules compared against:**
- `.`
- `.context`
- `cdd_guidance`
- `cdd_guidance/actions`
- `cdd_guidance/agents`
- `cdd_guidance/align`
- `cdd_guidance/builders`
- `cdd_guidance/catalog`
- `cdd_guidance/context_setup`
- `cdd_guidance/diagnostics`
- `cdd_guidance/patterns`
- `cdd_guidance/practices`
- `demos/spider-man-shopping`
- `harness`
- `harness/.context`
- `harness/agent_tools`
- `harness/annotations`
- `harness/apps`
- `harness/catalog_generator`
- `harness/chat`
- `harness/chat-ui`
- `harness/content_viewer`
- `harness/design_canvas`
- `harness/diagnostics`
- `harness/drawio`
- `harness/e2e_review`
- `harness/files_app`
- `harness/git`
- `harness/graph`
- `harness/guidance`
- `harness/guidance_actions`
- `harness/hooks`
- `harness/installation`
- `harness/markdown`
- `harness/mcp`
- `harness/panes`
- `harness/process`
- `harness/release`
- `harness/whiteboard`
- `harness/windows`
- `sandbox/mm3e`
- `sandbox/space-battle`
- `scripts`
- `scripts/names_exist`
- `scripts/unit_guard`
- `space`
- `space/.context`
- `space/guidance_panel`
- `space/kanban`
- `space/repo`
- `space/session`
- `story_tests`
- `story_tests/author-story-maps`
- `story_tests/build-design-canvas-screens`
- `story_tests/connect-sessions-across-channels-and-apps`
- `story_tests/deliver-work-with-context-guidance`
- `story_tests/draw-practice-models-on-claude-whiteboard`
- `story_tests/explore-stories-in-story-ui`
- `story_tests/interact-with-generated-content-using-guidance-panel`
- `story_tests/interact-with-knowledge-graph-using-ui-components`
- `story_tests/map-work-into-knowledge-graph`
- `story_tests/move-work-forward-from-chat-bar`
- `story_tests/move-work-forward-on-session-board`
- `story_tests/queue-prompts-for-later`
- `story_tests/read-files-in-content-viewer`
- `story_tests/register-and-install-toolsets`
- `story_tests/review-end-to-end-screens`
- `story_tests/review-generated-work-in-file-windows`
- `test-area/pml-web`
- `tools`
- `tools/.context`
- `tools/drawio_viewer`
- `tools/echo`
- `tools/error_display`
- `tools/granola`
- `tools/prompt_log`
- `tools/prompt_notify`
- `tools/prompt_queue`
- `tools/sub_agent`

## Summary

**Total graph violations:** 31
**Rules with graph hits:** 2
**Candidates for the judge to read:** 3. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**AI rules in scope:** 30

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-domain-source`

Rule text: [stories/stories.md:24](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L24)

### `read-all-source-context-in-full`

Rule text: [stories/stories.md:25](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L25)

### `do-not-invent-requirements`

Rule text: [stories/stories.md:26](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L26)

### `gwt-steps-trace-to-domain-operations`

Rule text: [stories/stories.md:190](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L190)

### `behavioral-and-system-observable-outcomes`

Rule text: [stories/stories.md:191](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L191)

### `explore-full-interaction-surface`

Rule text: [stories/stories.md:192](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L192)

### `edge-and-error-cases-have-scenarios`

Rule text: [stories/stories.md:193](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L193)

### `examples-trace-domain-model`

Rule text: [stories/stories.md:194](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L194)

### `example-cells-link-the-examples-they-name`

Rule text: [stories/stories.md:195](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L195)

### `reconcile-live-immediately`

Rule text: [stories/stories.md:196](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L196)

### `flagged-writes-intended-gwt`

Rule text: [stories/stories.md:197](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L197)

### `main-flow-first`

Rule text: [stories/stories.md:198](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L198)

### `scenarios-name-a-story-on-the-map`

Rule text: [stories/stories.md:199](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L199)

### `given-only-what-the-system-checks`

Rule text: [stories/stories.md:200](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L200)

### `given-names-complex-state-root-first`

Rule text: [stories/stories.md:201](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L201)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L128): Given `given checkout-flow and main both changed the same lines of *src/checkout/order.py*`: Given 'checkout-flow and main both changed the same lines of *src/checkout/order.py*' names Line before its aggregate root Cart; open with Cart, then its owned parts.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L161): Given `given origin's checkout-flow and ++checkout-flow's worktree++ both changed the same lines of *src/checkout/order.py*`: Given "origin's checkout-flow and ++checkout-flow's worktree++ both changed the same lines of *src/checkout/order.py*" names Line before its aggregate root Cart; open with Cart, then its owned parts.

### `but-marks-missing-state`

Rule text: [stories/stories.md:202](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L202)

**Candidates for the judge to read:** 3

- [?] **CANDIDATE** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L62): Then `but the branch checkout-flow stays on the commit it had`: But step should mark missing or absent state, not a consequence: 'the branch checkout-flow stays on the commit it had'.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L98): Then `but nothing is committed, pushed or merged`: But step should mark missing or absent state, not a consequence: 'nothing is committed, pushed or merged'.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L171): Then `but ++checkout-flow's worktree++ stays as it is`: But step should mark missing or absent state, not a consequence: "++checkout-flow's worktree++ stays as it is".

### `when-holds-the-operation`

Rule text: [stories/stories.md:203](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L203)

### `when-names-intent-not-interface-gesture`

Rule text: [stories/stories.md:204](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L204)

### `expressive-system-interactions`

Rule text: [stories/stories.md:205](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L205)

### `and-chaining`

Rule text: [stories/stories.md:206](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L206)

### `outline-requires-many-permutations`

Rule text: [stories/stories.md:207](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L207)

### `outline-examples-fill-every-placeholder`

Rule text: [stories/stories.md:208](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L208)

### `plain-english-gwt-steps`

Rule text: [stories/stories.md:209](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L209)

### `seed-prior-story-as-given`

Rule text: [stories/stories.md:210](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L210)

### `domain-terms-link-to-model`

Rule text: [stories/stories.md:211](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L211)

### `then-observes-an-example`

Rule text: [stories/stories.md:212](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L212)

**Graph violations:** 29

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L46): Then `then the branch checkout-flow has a new commit with the message *Place order refuses an empty cart*, holding *order.py* and *story-map.md*`: Then 'the branch checkout-flow has a new commit with the message *Place order refuses an empty cart*, holding *order.py* and *story-map.md*' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L47): Then `and the guidance panel shows that commit`: Then 'the guidance panel shows that commit' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L48): Then `and the working tree holds nothing uncommitted`: Then 'the working tree holds nothing uncommitted' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L54): Then `then the guidance panel shows the failure *commit message is required*`: Then 'the guidance panel shows the failure *commit message is required*' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L55): Then `but no commit is made, and *order.py* stays uncommitted`: Then 'no commit is made, and *order.py* stays uncommitted' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L61): Then `then the guidance panel shows the failure *nothing to commit in C:\dev\shop-checkout-flow: its working tree has no changes*`: Then 'the guidance panel shows the failure *nothing to commit in C:\\dev\\shop-checkout-flow: its working tree has no changes*' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L62): Then `but the branch checkout-flow stays on the commit it had`: Then 'the branch checkout-flow stays on the commit it had' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L68): Then `then the new commit on checkout-flow concludes the merge, with main as its second parent`: Then 'the new commit on checkout-flow concludes the merge, with main as its second parent' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L86): Then `then the guidance panel asks *Push checkout-flow and merge it to origin/main?*, saying *Commits the work, pushes its branch, merges it into the default branch and pushes that. The version is not raised; run /version first for a release.*`: Then 'the guidance panel asks *Push checkout-flow and merge it to origin/main?*, saying *Commits the work, pushes its branch, merges it into the default branch and pushes that. The version is not raised; run /version first for a release.*' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L88): Then `then the branch checkout-flow holds the change to *order.py* in a new commit, pushed to origin`: Then 'the branch checkout-flow holds the change to *order.py* in a new commit, pushed to origin' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L89): Then `and main on origin holds the change`: Then 'main on origin holds the change' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L90): Then `and the ++main clone++ is on main again, and ++checkout-flow's worktree++ on checkout-flow`: Then "the ++main clone++ is on main again, and ++checkout-flow's worktree++ on checkout-flow" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L91): Then `and the version in *pyproject.toml* is not raised`: Then 'the version in *pyproject.toml* is not raised' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L97): Then `then the question closes`: Then 'the question closes' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L98): Then `but nothing is committed, pushed or merged`: Then 'nothing is committed, pushed or merged' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L104): Then `then main on origin holds the change to *README.md*`: Then 'main on origin holds the change to *README.md*' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L111): Then `then master on origin holds the change to *order.py*`: Then 'master on origin holds the change to *order.py*' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L117): Then `then main holds the change to *session.log* beside checkout-flow's work`: Then "main holds the change to *session.log* beside checkout-flow's work" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L123): Then `then the branch checkout-flow holds *Billing totals* and the session's work, pushed to origin`: Then "the branch checkout-flow holds *Billing totals* and the session's work, pushed to origin" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L124): Then `and main on origin holds both`: Then 'main on origin holds both' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L130): Then `then the guidance panel shows *The push to main failed*, with the reason *checkout-flow does not merge into main; the merge was undone and nothing changed. Merge main into checkout-flow where checkout-flow is checked out, settle what they disagree on there, and try again.* and git's own words`: Then "the guidance panel shows *The push to main failed*, with the reason *checkout-flow does not merge into main; the merge was undone and nothing changed. Merge main into checkout-flow where checkout-flow is checked out, settle what they disagree on there, and try again.* and git's own words" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L131): Then `but main is not changed`: Then 'main is not changed' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L150): Then `then ++checkout-flow's worktree++ holds *Billing totals*`: Then "++checkout-flow's worktree++ holds *Billing totals*" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L151): Then `and the guidance panel shows the commit the branch is now on`: Then 'the guidance panel shows the commit the branch is now on' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L157): Then `then the branch checkout-flow stays on the commit it had`: Then 'the branch checkout-flow stays on the commit it had' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L163): Then `then the guidance panel shows the failure, naming origin/checkout-flow and checkout-flow, with git's own words`: Then "the guidance panel shows the failure, naming origin/checkout-flow and checkout-flow, with git's own words" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L164): Then `but ++checkout-flow's worktree++ is as it was, with no merge left half done`: Then "++checkout-flow's worktree++ is as it was, with no merge left half done" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L170): Then `then the guidance panel shows the failure, with git's own words`: Then "the guidance panel shows the failure, with git's own words" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/sync_session_branch_with_git_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\sync-session-branch-with-git\sync_session_branch_with_git_story.test.md#L171): Then `but ++checkout-flow's worktree++ stays as it is`: Then "++checkout-flow's worktree++ stays as it is" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.

### `step-says-more-than-an-example-name`

Rule text: [stories/stories.md:213](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L213)

### `scenarios-differ-in-when-or-outcome`

Rule text: [stories/stories.md:214](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L214)

### `repositories-called-only-by-the-flow`

Rule text: [stories/stories.md:215](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L215)

### `person-stories-show-the-person-acting`

Rule text: [stories/stories.md:216](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L216)
