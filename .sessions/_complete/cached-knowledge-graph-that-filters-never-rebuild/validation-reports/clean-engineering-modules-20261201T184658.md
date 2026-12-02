# Graph rule validation

**Generated:** 2026-12-01 18:47:14 UTC
**Project:** graph
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-cached-knowledge-graph-t\.sessions\cached-knowledge-graph-that-filters-never-rebuild\.context\checked-graphs\clean-engineering-modules-20261201T184658\graph.json`

**The session's graph also held, and practice-wide rules compared against:**
- `.`
- `../story_tests`
- `.context`
- `app`
- `app/explorer`
- `app/filter`
- `app/graph`
- `app/labels`
- `app/source`

## Summary

**Total graph violations:** 51
**Rules with graph hits:** 3
**No graph rule ran on:** `.context/module-context.md`. The graph read no node from them, so only the AI rules judge them.
**AI rules in scope:** 22

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-source`

Rule text: [clean_engineering/clean_engineering.md:18](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L18)

### `do-not-invent-terms`

Rule text: [clean_engineering/clean_engineering.md:19](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L19)

### `do-not-invent-parallel-object-models`

Rule text: [clean_engineering/clean_engineering.md:20](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L20)

### `domain-nouns-only`

Rule text: [clean_engineering/clean_engineering.md:130](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L130)

### `named-seam-and-constraint`

Rule text: [clean_engineering/clean_engineering.md:131](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L131)

### `high-cohesion`

Rule text: [clean_engineering/clean_engineering.md:132](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L132)

### `no-module-per-class`

Rule text: [clean_engineering/clean_engineering.md:133](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L133)

### `single-boundary`

Rule text: [clean_engineering/clean_engineering.md:134](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L134)

### `deep-module`

Rule text: [clean_engineering/clean_engineering.md:138](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L138)

### `abstraction-focus`

Rule text: [clean_engineering/clean_engineering.md:139](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L139)

### `language-opens-the-card`

Rule text: [clean_engineering/clean_engineering.md:140](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L140)

### `purpose-before-mechanism`

Rule text: [clean_engineering/clean_engineering.md:141](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L141)

### `public-seam-only`

Rule text: [clean_engineering/clean_engineering.md:142](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L142)

### `use-typed-signatures`

Rule text: [clean_engineering/clean_engineering.md:143](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L143)

### `general-purpose-surface`

Rule text: [clean_engineering/clean_engineering.md:144](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L144)

### `temporal-independence`

Rule text: [clean_engineering/clean_engineering.md:145](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L145)

### `seam-names-current-code`

Rule text: [clean_engineering/clean_engineering.md:146](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L146)

### `one-way-deps`

Rule text: [clean_engineering/clean_engineering.md:150](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L150)

### `depend-toward-stability`

Rule text: [clean_engineering/clean_engineering.md:151](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L151)

### `extensions-live-with-the-domain`

Rule text: [clean_engineering/clean_engineering.md:152](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L152)

### `low-coupling`

Rule text: [clean_engineering/clean_engineering.md:153](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L153)

### `layer-separation`

Rule text: [clean_engineering/clean_engineering.md:154](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L154)

### `declared-exception-raised-by-a-test`

Rule text: a graph rule, written in no practice document

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [app/graph/graph-api.ts](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\app\graph\graph-api.ts#L7): OoadClass `GraphCallFailure`: No test names the exception 'GraphCallFailure', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*

### `delete-unused-classes`

Rule text: [clean_engineering/clean_engineering.md:288](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L288)

**Graph violations:** 16

- [X] **ERROR** **[graph rule]** - [.context/graph-populate-model.md](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\.context\graph-populate-model.md): OoadClass `A practice in the graph (PracticeReading)`: Class 'A practice in the graph (PracticeReading)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [.context/graph-populate-model.md](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\.context\graph-populate-model.md): OoadClass `Explorer answers`: Class 'Explorer answers': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [.context/graph-populate-model.md](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\.context\graph-populate-model.md): OoadClass `FilterRequest, FilterChoices, Filter (node_filter.py)`: Class 'FilterRequest, FilterChoices, Filter (node_filter.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [.context/graph-populate-model.md](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\.context\graph-populate-model.md): OoadClass `GraphBuild (graph_build.py)`: Class 'GraphBuild (graph_build.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [.context/graph-populate-model.md](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\.context\graph-populate-model.md): OoadClass `GraphPractices (graph_practices.py)`: Class 'GraphPractices (graph_practices.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [.context/graph-populate-model.md](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\.context\graph-populate-model.md): OoadClass `GraphReads (graph_reads.py)`: Class 'GraphReads (graph_reads.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [.context/graph-populate-model.md](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\.context\graph-populate-model.md): OoadClass `LoadScope (load_scope.py)`: Class 'LoadScope (load_scope.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [.context/graph-populate-model.md](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\.context\graph-populate-model.md): OoadClass `What a practice declares on its PracticeGuidance`: Class 'What a practice declares on its PracticeGuidance': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [.context/graph-populate-model.md](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\.context\graph-populate-model.md): OoadClass `graph.json`: Class 'graph.json': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [.context/graph-populate-model.md](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\.context\graph-populate-model.md#L298): OoadClass `_EDGE_ORDER`: Class '_EDGE_ORDER': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [.context/graph-populate-model.md](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\.context\graph-populate-model.md#L566): OoadClass `Nodes`: Class 'Nodes': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [.context/graph-populate-model.md](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\.context\graph-populate-model.md#L579): OoadClass `Edges`: Class 'Edges': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [.context/graph-populate-model.md](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\.context\graph-populate-model.md#L594): OoadClass `Rules`: Class 'Rules': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [practice_reading.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\practice_reading.py#L22): OoadClass `PracticeReading`: Class 'PracticeReading': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [practice_reading.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\practice_reading.py#L195): OoadClass `RegisteredPracticeTypes`: Class 'RegisteredPracticeTypes': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [schema_conformance.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\schema_conformance.py#L82): OoadClass `ConformsToSchema`: Class 'ConformsToSchema': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*

### `delete-unused-operations`

Rule text: [clean_engineering/clean_engineering.md:289](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L289)

**Graph violations:** 34

- [X] **ERROR** **[graph rule]** - [app/explorer/explorer-filter.ts](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\app\explorer\explorer-filter.ts#L41): Property `offered`: Property 'offered': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [app/explorer/explorer-filter.ts](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\app\explorer\explorer-filter.ts#L76): Operation `apply`: Operation 'apply': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [app/source/source-folding.ts](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\app\source\source-folding.ts#L99): Operation `from`: Operation 'from': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [app/source/source-folding.ts](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\app\source\source-folding.ts#L117): Operation `bindIn`: Operation 'bindIn': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [explorer.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\explorer.py#L55): Property `trees`: Property 'trees': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [explorer.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\explorer.py#L60): Property `rebuilt_because`: Property 'rebuilt_because': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [explorer.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\explorer.py#L296): Property `start_line`: Property 'start_line': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [explorer.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\explorer.py#L301): Property `end_line`: Property 'end_line': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [graph_build.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\graph_build.py#L183): Operation `from_text`: Operation 'from_text': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [graph_build.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\graph_build.py#L220): Property `modules`: Property 'modules': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [graph_build.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\graph_build.py#L230): Operation `held_practices`: Operation 'held_practices': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [graph_build.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\graph_build.py#L252): Operation `changes`: Operation 'changes': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [graph_build.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\graph_build.py#L258): Property `text`: Property 'text': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [graph_manifest.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\graph_manifest.py#L84): Property `record`: Property 'record': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [graph_manifest.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\graph_manifest.py#L139): Operation `state_of`: Operation 'state_of': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [graph_manifest.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\graph_manifest.py#L257): Operation `of_code`: Operation 'of_code': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [graph_manifest.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\graph_manifest.py#L269): Property `folders`: Property 'folders': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [graph_manifest.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\graph_manifest.py#L361): Property `needs_rebuild`: Property 'needs_rebuild': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [graph_worker.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\graph_worker.py#L25): Operation `main`: Operation 'main': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [imported_modules.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\imported_modules.py#L31): Operation `of_files`: Operation 'of_files': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [practice_node_types.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\practice_node_types.py#L44): Operation `links`: Operation 'links': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [practice_node_types.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\practice_node_types.py#L95): Operation `read_types`: Operation 'read_types': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [practice_node_types.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\practice_node_types.py#L100): Operation `node_type_of`: Operation 'node_type_of': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [practice_node_types.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\practice_node_types.py#L105): Operation `key_of`: Operation 'key_of': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [practice_node_types.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\practice_node_types.py#L110): Operation `is_child_list`: Operation 'is_child_list': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [practice_node_types.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\practice_node_types.py#L115): Operation `order_of`: Operation 'order_of': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [practice_node_types.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\practice_node_types.py#L149): Operation `node_types`: Operation 'node_types': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [practice_reading.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\practice_reading.py#L184): Operation `context_documents`: Operation 'context_documents': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [practice_rule.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\practice_rule.py#L24): Operation `decided_values`: Operation 'decided_values': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [practice_rule.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\practice_rule.py#L79): Operation `for_practice`: Operation 'for_practice': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [schema_edges.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\schema_edges.py#L51): Operation `from_node_type`: Operation 'from_node_type': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [schema_edges.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\schema_edges.py#L61): Property `node_types`: Property 'node_types': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [violation.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\violation.py#L32): Property `number`: Property 'number': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [violation.py](C:\dev\abd-cdd-cached-knowledge-graph-t\harness\graph\violation.py#L37): Property `text`: Property 'text': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
