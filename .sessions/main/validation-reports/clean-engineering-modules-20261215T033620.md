# Graph rule validation

**Generated:** 2026-12-15 03:36:20 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\clean-engineering-modules-20261215T033620\graph.json`

**The session's graph also held, and practice-wide rules compared against:**
- `.`
- `.context`
- `cdd_guidance`
- `cdd_guidance/actions`
- `cdd_guidance/builders`
- `cdd_guidance/catalog`
- `cdd_guidance/patterns`
- `cdd_guidance/practices`
- `harness`
- `harness/.context`
- `harness/apps`
- `harness/chat`
- `harness/chat-ui`
- `harness/e2e_review`
- `harness/files_app`
- `harness/graph`
- `harness/installation`
- `harness/mcp`
- `harness/metrics`
- `harness/process`
- `scripts`
- `space`
- `space/.context`
- `space/kanban`
- `space/session`
- `story_tests/author-story-maps`
- `story_tests/connect-sessions-across-channels-and-apps`
- `story_tests/deliver-work-with-context-guidance`
- `story_tests/explore-stories-in-story-ui`
- `story_tests/interact-with-generated-content-using-guidance-panel`
- `story_tests/interact-with-knowledge-graph-using-ui-components`
- `story_tests/map-work-into-knowledge-graph`
- `story_tests/move-work-forward-from-chat-bar`
- `story_tests/move-work-forward-on-board`
- `story_tests/queue-prompts-for-later`
- `story_tests/read-files-in-content-viewer`
- `story_tests/register-and-install-toolsets`
- `story_tests/review-generated-work-in-file-windows`
- `test-area/pml-web`
- `tools`
- `tools/prompt_notify`
- `tools/prompt_queue`

## Summary

**Total graph violations:** 34
**Rules with graph hits:** 4
**Candidates for the judge to read:** 7. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**AI rules in scope:** 23

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-source`

Rule text: [clean_engineering/clean_engineering.md:18](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L18)

### `do-not-invent-terms`

Rule text: [clean_engineering/clean_engineering.md:19](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L19)

### `do-not-invent-parallel-object-models`

Rule text: [clean_engineering/clean_engineering.md:20](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L20)

### `domain-nouns-only`

Rule text: [clean_engineering/clean_engineering.md:140](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L140)

### `named-seam-and-constraint`

Rule text: [clean_engineering/clean_engineering.md:141](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L141)

### `high-cohesion`

Rule text: [clean_engineering/clean_engineering.md:142](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L142)

### `no-module-per-class`

Rule text: [clean_engineering/clean_engineering.md:143](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L143)

### `single-boundary`

Rule text: [clean_engineering/clean_engineering.md:144](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L144)

### `deep-module`

Rule text: [clean_engineering/clean_engineering.md:148](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L148)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' exposes 7 of its 17 methods to other modules, more than the 5 that 35% allows; they are the public methods of its 1 public classes of 1: FileSwap. Hide more behind fewer public methods.

### `abstraction-focus`

Rule text: [clean_engineering/clean_engineering.md:149](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L149)

### `language-opens-the-card`

Rule text: [clean_engineering/clean_engineering.md:150](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L150)

### `purpose-before-mechanism`

Rule text: [clean_engineering/clean_engineering.md:151](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L151)

### `public-seam-only`

Rule text: [clean_engineering/clean_engineering.md:152](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L152)

### `use-typed-signatures`

Rule text: [clean_engineering/clean_engineering.md:153](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L153)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/process/file_swap.py](C:\dev\abd-context-driven-delivery\harness\process\file_swap.py#L106): Parameter `opened`: Parameter 'opened' is missing a type annotation.

### `general-purpose-surface`

Rule text: [clean_engineering/clean_engineering.md:154](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L154)

### `temporal-independence`

Rule text: [clean_engineering/clean_engineering.md:155](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L155)

### `seam-names-current-code`

Rule text: [clean_engineering/clean_engineering.md:156](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L156)

**Graph violations:** 31

- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' card names 'LaunchedProcess' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' card names 'OutsideJobLauncher' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' card names 'AppendOnlyLog' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' card names 'OutsideJobStartFailed' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' card names 'PidFileUnreadable' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' card names 'BackgroundStart' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' card names 'PythonInterpreter' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' card names 'ExclusivePort' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' card names 'RunningProcess' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' card names 'ProcessNotStopped' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' card names 'StarterBoundJob' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' card names 'JobNotMade' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' card names 'ClaudeChatProcess' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' card names 'CappedLogFile' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' card names 'LogTimestamp' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' card names 'ServedAnswers' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' card names 'HeldForAnswer' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' card names 'LockFile' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' card names 'LockFileHeld' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' card names 'ServerDaemon' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' card names 'RunningServer' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' card names 'ServerDidNotStart' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' card names 'ServerFolderMissing' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' card names 'ServerPortHeldByAnother' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' card names 'ServerRestartFailed' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' card names 'ProcessStart' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' card names 'EnvironmentChanges' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' card names 'ChatEnvironment' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' card names 'RemovedFolder' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' card names 'ClearedSpace' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' card names the dependency 'harness/git', which its code does not import. *(outside the paths this validate was given)*

### `one-way-deps`

Rule text: [clean_engineering/clean_engineering.md:160](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L160)

### `depend-toward-stability`

Rule text: [clean_engineering/clean_engineering.md:161](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L161)

### `extensions-live-with-the-domain`

Rule text: [clean_engineering/clean_engineering.md:162](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L162)

### `low-coupling`

Rule text: [clean_engineering/clean_engineering.md:163](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L163)

### `layer-separation`

Rule text: [clean_engineering/clean_engineering.md:164](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L164)

### `target-only-where-risk-is-real`

Rule text: [performance/performance.md:121](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L121)

### `avoid-vague-parameter-names`

Rule text: [clean_engineering/clean_engineering.md:287](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L287)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [harness/process/file_swap.py](C:\dev\abd-context-driven-delivery\harness\process\file_swap.py#L58): Parameter `data`: Parameter 'data' is vague. Use a domain-specific name.
- [?] **CANDIDATE** **[graph rule]** - [harness/process/file_swap.py](C:\dev\abd-context-driven-delivery\harness\process\file_swap.py#L58): Operation `write_bytes`: Parameter 'data' in 'write_bytes' is vague.

### `check-use-the-graph-cannot-see`

Rule text: [clean_engineering/clean_engineering.md:312](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L312)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [harness/process/file_swap.py](C:\dev\abd-context-driven-delivery\harness\process\file_swap.py#L58): Operation `write_bytes`: Operation 'write_bytes': no use the graph can see, but 23 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [harness/process/file_swap.py](C:\dev\abd-context-driven-delivery\harness\process\file_swap.py#L101): Operation `read_bytes`: Operation 'read_bytes': no use the graph can see, but 23 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*

### `limit-average-class-complexity`

Rule text: [clean_engineering/clean_engineering.md:432](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L432)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/process](C:\dev\abd-context-driven-delivery\harness\process#L1): Module `process`: Module 'process' has classes whose total complexity averages 29 (the paths through all a class's methods, added up), over the limit of 15. Take the branching out of its most complex classes, into classes of their own or into data a smaller method looks up.

### `make-module-only-operations-private`

Rule text: [clean_engineering/clean_engineering.md:313](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L313)

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [harness/process/file_swap.py](C:\dev\abd-context-driven-delivery\harness\process\file_swap.py#L132): Operation `swap_in`: Operation 'swap_in': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*

### `prefer-class-operations`

Rule text: [clean_engineering/clean_engineering.md:278](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L278)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [harness/process/file_swap.py](C:\dev\abd-context-driven-delivery\harness\process\file_swap.py#L150): OoadClass `FileSwap`: Module function '_replace' (line 150) is only used from 'FileSwap'. Move it onto 'FileSwap' as a method.
- [?] **CANDIDATE** **[graph rule]** - [harness/process/file_swap.py](C:\dev\abd-context-driven-delivery\harness\process\file_swap.py#L189): OoadClass `FileSwap`: Module function '_windows_handle' (line 189) is only used from 'FileSwap'. Move it onto 'FileSwap' as a method.
