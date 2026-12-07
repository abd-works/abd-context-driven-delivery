# Graph rule validation

**Generated:** 2026-12-04 09:05:40 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\bdd-realization-20261204T090041\graph.json`

**The session's graph also held, and practice-wide rules compared against:**
- `.`
- `.context`
- `cdd_guidance`
- `cdd_guidance/actions`
- `cdd_guidance/align`
- `cdd_guidance/builders`
- `cdd_guidance/catalog`
- `cdd_guidance/context_setup`
- `cdd_guidance/diagnostics`
- `cdd_guidance/patterns`
- `cdd_guidance/practices`
- `harness`
- `harness/.context`
- `harness/agent_tools`
- `harness/annotations`
- `harness/apps`
- `harness/catalog_generator`
- `harness/chat`
- `harness/chat-ui`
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
- `harness/process`
- `harness/release`
- `harness/whiteboard`
- `scripts`
- `scripts/names_exist`
- `scripts/unit_guard`
- `space`
- `space/.context`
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
- `story_tests/map-work-into-knowledge-graph`
- `story_tests/move-work-forward-from-chat-bar`
- `story_tests/move-work-forward-on-session-board`
- `story_tests/queue-prompts-for-later`
- `story_tests/register-and-install-toolsets`
- `story_tests/review-end-to-end-screens`
- `story_tests/review-generated-work-in-file-viewer`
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

**Total graph violations:** 2
**Rules with graph hits:** 2
**Candidates for the judge to read:** 1. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**AI rules in scope:** 17

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `observable-behavior`

Rule text: [bdd/bdd.md:109](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\bdd\bdd.md#L109)

### `domain-practice-alignment`

Rule text: [bdd/bdd.md:110](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\bdd\bdd.md#L110)

### `usage-order-behaviors`

Rule text: [bdd/bdd.md:111](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\bdd\bdd.md#L111)

### `describe-is-subject-not-internal`

Rule text: [bdd/bdd.md:112](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\bdd\bdd.md#L112)

### `describe-is-plain-english`

Rule text: [bdd/bdd.md:113](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\bdd\bdd.md#L113)

### `shared-describe-subject`

Rule text: [bdd/bdd.md:114](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\bdd\bdd.md#L114)

### `state-not-when`

Rule text: [bdd/bdd.md:115](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\bdd\bdd.md#L115)

### `nest-by-enabling-events`

Rule text: [bdd/bdd.md:116](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\bdd\bdd.md#L116)

### `context-setup-expresses-state`

Rule text: [bdd/bdd.md:117](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\bdd\bdd.md#L117)

### `full-surface-coverage`

Rule text: [bdd/bdd.md:118](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\bdd\bdd.md#L118)

### `scan-fixture-pair`

Rule text: [bdd/bdd.md:119](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\bdd\bdd.md#L119)

### `strip-helpers-to-domain-calls`

Rule text: [bdd/bdd.md:245](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\bdd\bdd.md#L245)

### `full-call-graph-per-observation`

Rule text: [bdd/bdd.md:246](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\bdd\bdd.md#L246)

### `external-systems-at-their-boundary`

Rule text: [bdd/bdd.md:247](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\bdd\bdd.md#L247)

### `no-typescript-internals`

Rule text: [bdd/bdd.md:248](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\bdd\bdd.md#L248)

### `sketch-fidelity`

Rule text: [bdd/bdd.md:249](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\bdd\bdd.md#L249)

### `hierarchy-preservation`

Rule text: [bdd/bdd.md:250](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\bdd\bdd.md#L250)

### `conforms-to-schema`

Rule text: a graph rule, written in no practice document

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [tools/prompt_queue/prompt_queue_spec.py](C:\dev\abd-context-driven-delivery\tools\prompt_queue\prompt_queue_spec.py#L1): Spec `prompt_queue_spec`: Spec 'prompt_queue_spec' has no descriptions relationship to Description, which the bdd practice schema requires.

### `layer-isolation`

Rule text: [bdd/bdd.md:334](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\bdd\bdd.md#L334)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [tools/prompt_queue/prompt_queue_spec.py](C:\dev\abd-context-driven-delivery\tools\prompt_queue\prompt_queue_spec.py#L1): Spec `prompt_queue_spec`: Spec patches infrastructure at import time; isolate layers through ports and adapters.

### `stubbed-boundary-has-heavy-coverage`

Rule text: a graph rule, written in no practice document

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [tools/prompt_queue/prompt_queue_spec.py](C:\dev\abd-context-driven-delivery\tools\prompt_queue\prompt_queue_spec.py#L1): Spec `prompt_queue_spec`: tools/prompt_queue/prompt_queue_spec.py:429: a unit spec stubs a boundary with patch, and no heavy or e2e example has one of its `should` sentences under the subject '': run that boundary for real in one.
