# BddModel

*BddModel* is one spec: descriptions, the contexts nested under them, and the observations (`it`) at every level. A sketch, a markdown tree, a Python (Mamba) spec, a TypeScript spec, and a saved knowledge graph all read into the same tree, and every format writes from it. `that` and `with` lines are contexts; the name carries the word.

Callers do not construct a format class directly. `Bdd.render` (through `PracticeGuidance.render`) picks the adapter `Bdd` lists under `formats` — `sketch`, `markdown`, `python`, `typescript`, `graph` — parses the source into a *BddModel*, and asks the target format's adapter to `render` it.

```
model = PythonBddModel().parse(text)
markdown = BddModel().render(model)
```

# practices/bdd/model

- **Purpose:** Keep observable behaviour as one describe tree — descriptions, contexts, observations — so a sketch and a spec file stay the same hierarchy every later fidelity reads, and so the graph can check BDD rules against facts each node carries.
- **Seam (terms):** BddModel, SketchBddModel, BehaviorHierarchyModel, CodeBddModel, PythonBddModel, TypeScriptBddModel, GraphBddModel, BehaviorNode, Description, Context, Observation, UnreadableSpec
- **Dependencies (one-way):** harness/graph (*ModelNode*, *ModelChildren*, *Graph*, *Node*, *Edge*), practices/clean_engineering/model (*CodeBody*, *CodeLanguage*, *WrittenBlock*, *CallGraphEntry*), practices/sketch_document (*SketchOutline*), harness/guidance (*SketchLens*)

*ModelNode*, *ModelChildren*, *CodeBody*, *CodeLanguage*, *WrittenBlock*, and *CallGraphEntry* are owned by the modules above; this model only uses them.

## BehaviorNode : CodeReadWith

Every description, context, and observation. It knows its own source lines and the facts BDD graph rules read; the block it was written as (`written`) and its setup are *CodeReadWith*'s, shared with the story map's nodes read from code.

+ BehaviorNode(name: str, sequential_order: int = 1, graph: Graph | None = None)
------
+ name: str
+ sequential_order: int
+ line: int
+ end_line: int
+ written: WrittenBlock | None
	// how the block was written in the language it was read from; None when it came from a sketch or markdown
+ setup: CodeBody
	// the code above the first child: before blocks, shared fields, helpers. Empty outside code
+ expect_count: int
+ has_implementation: bool
+ private_probe: dict
	// the first line that asserts on, reads, or calls a private member; empty when there is none
----
	// keep written and setup, so a copy in another format can still write them back
+ load_span_facts(span: str): None
	// fills expect_count, has_implementation, and private_probe from this node's own lines. What an observation and
	// its setups call is read when the graph links them (ObservationLinks), from their lines, by the spec's own file as
	// Clean Engineering's index knows it (`CodeIndex.file(spec, imports).members_called_in(CodeSpan)`); a block that
	// cleans up after the observations (`with after.each:`, `afterEach(...)`) is no part of a setup, since the event
	// an observation follows is what its setup does, not what is undone after it

## Description : BehaviorNode

+ Description(name: str, sequential_order: int = 1)
------
+ contexts: ModelChildren[Context]
+ observations: ModelChildren[Observation]
	// spec code often puts it straight under the outermost describe
+ ordered_under: tuple = ("Spec",)
----
	// a copy with its contexts and observations

## Context : BehaviorNode

+ Context(name: str, sequential_order: int = 1)
	// a nested context is a context whose parent is a context
------
+ contexts: ModelChildren[Context]
+ observations: ModelChildren[Observation]
+ ordered_under: tuple = ("Description", "Context")
----

## Observation : BehaviorNode

+ Observation(name: str, sequential_order: int = 1, graph: Graph | None = None)
------
+ body: CodeBody
	// the test body as read, in the language it was written in. Empty at behavior fidelity
+ call_graph: list[CallGraphEntry]
	// the realization: the calls this observation makes, written at realization fidelity
+ surface_lines: list[str]
	// the `->` lines that name what the observation calls first
+ ordered_under: tuple = ("Description", "Context")
----
	// also keeps body

## BddModel : ModelNode

The spec, and the `markdown` format at the realization fidelity: a BDD realization document, its title naming the spec, then its describe tree in headings, each observation's realization in a fenced block above its `it` line.

+ BddModel(graph: Graph | None = None)
------
+ descriptions: ModelChildren[Description]
	// composition — a description has no spec outside this spec
+ preamble: CodeBody
	// the code above the first description as read: imports and helpers. Empty outside code
+ written: WrittenBlock | None
+ patches_infrastructure: bool
+ signature_marker: bool
+ developed: bool
	// no `it` still carries a signature marker and the spec asserts: a finished test, past behavior fidelity, which the behavior-only rules leave alone
+ top_level_describes: list[str]
	// the name of each outermost describe, as the spec's language model read it
+ imported_classes: list[list[str]]
	// each class name the spec file imports with the module it names it from, which its observations and describes are linked through
+ private_probe: dict
----
+ parse(text: str): BddModel
	// reads a realization document in its heading notation
+ parse_code(text: str): BddModel
	// each code format reads its own syntax
+ render(canonical: BddModel, previous: str | None = None): str
	// a realization document: its title, then its describe tree in headings, with fenced realizations
+ load_source_facts(text: str): None
	// fills the facts the whole spec file owns
+ behavior_nodes(): list[BehaviorNode]
	// every description, context, and observation, parents first
+ add_child(kind: str, name: str, order: int | None = None): Description
	// every block at the top of a spec is a description, whatever kind its file wrote it as
+ node_at(path: tuple): BddModel | Description | Context | Observation | None
	// path is the names from the description down; the spec itself at the empty path, None when this spec has no such block

## SketchBddModel : BddModel

The `sketch` format.
------
----
+ parse(text: str): BddModel
	// an integrated sketch: only its BDD section
	-> SketchOutline.body_for

## BehaviorHierarchyModel : BddModel

The `markdown` format at the behavior fidelity: the plain-English behavior hierarchy that fidelity starts from and writes, a subject at the margin, each state indented under the block that holds it and each `it` line under its state, two spaces a level. *BddFormats* renders markdown through it at the behavior fidelity, so each fidelity's markdown reads back what that fidelity writes.
------
----
+ parse(text: str): BddModel
	// each node at the line that writes it; blank lines, comments and headings hold none
+ render(canonical: BddModel, written: Written): str
	// the indented hierarchy; refused for a finished spec, whose test bodies it loses

## CodeBddModel : BddModel

A spec written as code. The walk and the rule for each body live here; a language only spells the lines.

------
+ language: CodeLanguage
----
+ parse(text: str): CodeBddModel
	-> check_readable(text)
	-> parse_code(text)
+ check_readable(text: str): None
	// raises UnreadableSpec when text is not valid code in this language
+ render(canonical: BddModel, previous: str | None = None): str
	Invariant: a block written in this language under the same name is written back exactly as read
	Invariant: a test body from another language is commented out above the signature marker, so development fidelity still counts every it that is not written in this language
	// previous set: each block keeps the previous file's setup or body when the canonical one is not in this language
	// an empty body: the realization call graph as comments, then marker_line
+ default_imports(): list[str]
+ top_level_gap(): list[str]
+ block_open(kind: str, name: str): str
	// kind is description, context, or it
+ block_close(): list[str]
+ empty_block(): list[str]
+ marker_line(): str
	// a line that holds the comment "BDD: SIGNATURE" and is valid as the whole body of an it
+ blocks_imported(text: str): str

## PythonBddModel : CodeBddModel

The `python` format: Mamba `with description(...)`, `with context(...)`, `with it(...)`.

------
+ language: CodeLanguage
	// PYTHON (the source_code constant)
----
+ check_readable(text: str): None
+ parse_code(text: str): PythonBddModel
+ default_imports, top_level_gap, block_open, empty_block, marker_line
	// Python spelling only. The marker is `pass  # BDD: SIGNATURE`
+ blocks_imported(text: str): str

## TypeScriptBddModel : CodeBddModel

The `typescript` format: `describe`, `context`, `it`, and Playwright's `test.describe` and `test`.

------
+ language: CodeLanguage
	// TYPESCRIPT (the source_code constant)
----
+ parse_code(text: str): TypeScriptBddModel
	// each outermost describe call is added through BddModel.add_child, each call inside one through DescribeBlock.add_child
	-> DescribeCalls.describes
+ default_imports, block_open, block_close
	// TypeScript spelling only. The marker is `// BDD: SIGNATURE`

## DescribeCalls

Every describe, context, it, and test call of a script spec whose parentheses and callback both close, each adopted by the innermost describe or context around it.

+ DescribeCalls(text: str)
------
+ roots: list[DescribeCall]
----
+ describes: list[DescribeCall]
	// the outermost describe calls: the spec's descriptions

## DescribeCall : BraceCall

One `describe`, `context`, `it`, or `test` call, with the lines of its file it spans.

+ DescribeCall(text: str, match: Match, file_lines: list[str])
------
+ kind: str
+ children: list[DescribeCall]
----
+ is_observation: bool
+ behavior_kind: str
	// "it" for an it or a test, else "context"
+ first_line, last_line: int
+ is_inline: bool
+ inside: tuple[int, int]
+ whole_lines, heading_lines, inside_lines, close_lines: list[str]
+ encloses(other: DescribeCall): bool
+ adopt(child: DescribeCall): None

## GraphBddModel : BddModel

The `graph` format, read only: a saved knowledge graph read into descriptions whose observations carry their realization.
------
----
+ parse(text: str): GraphBddModel
	// the behaviour tree is the graph's bdd nodes in each spec file's order
	// each observation's call graph starts at what its invokes edges name and follows the interactions of the member the Clean Engineering practice's model documents describe on the card the class is written at, each interaction followed by the link it writes to its class's heading, cut at a repeat or six calls deep
	-> Node.fact
	-> Edge.fact

## UnreadableSpec : ValueError

A spec file that is not valid code. Read as an empty spec, a render over it would replace every test body.

+ UnreadableSpec(language: str, error: SyntaxError)
------
+ line: int
----
