# Graph rule validation

**Generated:** 2026-12-06 01:57:35 UTC
**Project:** abd-cdd-graph-fixes
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-graph-fixes\.sessions\graph-fixes\.context\checked-graphs\stories-scenarios-20261206T015727\graph.json`

**The session's graph also held, and practice-wide rules compared against:**
- `.context`
- `.context/increments`
- `story_tests/author-story-maps`
- `story_tests/build-design-canvas-screens`
- `story_tests/connect-sessions-across-channels-and-apps`
- `story_tests/deliver-work-with-context-guidance`
- `story_tests/draw-practice-models-on-claude-whiteboard`
- `story_tests/explore-stories-in-story-ui`
- `story_tests/map-work-into-knowledge-graph`
- `story_tests/move-work-forward-from-chat-bar`
- `story_tests/move-work-forward-on-session-board`
- `story_tests/queue-prompts-for-later`
- `story_tests/register-and-install-toolsets`
- `story_tests/review-end-to-end-screens`
- `story_tests/review-generated-work-in-file-viewer`
- `test-area/pml-web`

## Summary

**No graph rule violations.** All scanned graph rules passed.
**Candidates for the judge to read:** 3. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**AI rules in scope:** 29

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-domain-source`

Rule text: [stories/stories.md:24](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L24)

### `read-all-source-context-in-full`

Rule text: [stories/stories.md:25](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L25)

### `do-not-invent-requirements`

Rule text: [stories/stories.md:26](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L26)

### `formats-share-identity`

Rule text: [stories/stories.md:27](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L27)

### `gwt-steps-trace-to-domain-operations`

Rule text: [stories/stories.md:191](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L191)

### `behavioral-and-system-observable-outcomes`

Rule text: [stories/stories.md:192](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L192)

### `explore-full-interaction-surface`

Rule text: [stories/stories.md:193](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L193)

### `edge-and-error-cases-have-scenarios`

Rule text: [stories/stories.md:194](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L194)

### `examples-trace-domain-model`

Rule text: [stories/stories.md:195](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L195)

### `reconcile-live-immediately`

Rule text: [stories/stories.md:196](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L196)

### `flagged-writes-intended-gwt`

Rule text: [stories/stories.md:197](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L197)

### `main-flow-first`

Rule text: [stories/stories.md:198](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L198)

### `scenarios-name-a-story-on-the-map`

Rule text: [stories/stories.md:199](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L199)

### `given-only-what-the-system-checks`

Rule text: [stories/stories.md:200](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L200)

### `given-names-complex-state-root-first`

Rule text: [stories/stories.md:201](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L201)

### `but-marks-missing-state`

Rule text: [stories/stories.md:202](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L202)

### `when-holds-the-operation`

Rule text: [stories/stories.md:203](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L203)

### `when-names-intent-not-interface-gesture`

Rule text: [stories/stories.md:204](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L204)

**Candidates for the judge to read:** 3

- [?] **CANDIDATE** **[graph rule]** - [story_tests/move-work-forward-from-chat-bar/generate-fidelity-outputs-in-chat-bar/generate_fidelity_outputs_in_chat_bar_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\move-work-forward-from-chat-bar\generate-fidelity-outputs-in-chat-bar\generate_fidelity_outputs_in_chat_bar_story.test.md#L90): When `when the Person presses the markdown chip on the chat bar while another chat presses the diagram chip on the same session`: When step 'the Person presses the markdown chip on the chat bar while another chat presses the diagram chip on the same session' names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/move-work-forward-from-chat-bar/generate-fidelity-outputs-in-chat-bar/generate_fidelity_outputs_in_chat_bar_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\move-work-forward-from-chat-bar\generate-fidelity-outputs-in-chat-bar\generate_fidelity_outputs_in_chat_bar_story.test.md#L97): When `when Claude Code presses the format drawio on checkout-flow's guidance selection`: When step "Claude Code presses the format drawio on checkout-flow's guidance selection" names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/move-work-forward-from-chat-bar/generate-fidelity-outputs-in-chat-bar/generate_fidelity_outputs_in_chat_bar_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\move-work-forward-from-chat-bar\generate-fidelity-outputs-in-chat-bar\generate_fidelity_outputs_in_chat_bar_story.test.md#L106): When `when the Person presses the markdown chip off on the chat bar`: When step 'the Person presses the markdown chip off on the chat bar' names a UI gesture; state the domain intent instead.

### `expressive-system-interactions`

Rule text: [stories/stories.md:205](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L205)

### `and-chaining`

Rule text: [stories/stories.md:206](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L206)

### `outline-requires-many-permutations`

Rule text: [stories/stories.md:207](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L207)

### `plain-english-gwt-steps`

Rule text: [stories/stories.md:208](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L208)

### `seed-prior-story-as-given`

Rule text: [stories/stories.md:209](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L209)

### `domain-terms-link-to-model`

Rule text: [stories/stories.md:210](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L210)

### `then-observes-an-example`

Rule text: [stories/stories.md:211](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L211)

### `step-says-more-than-an-example-name`

Rule text: [stories/stories.md:212](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L212)

### `scenarios-differ-in-when-or-outcome`

Rule text: [stories/stories.md:213](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L213)

### `repositories-called-only-by-the-flow`

Rule text: [stories/stories.md:214](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L214)

### `person-stories-show-the-person-acting`

Rule text: [stories/stories.md:215](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L215)
