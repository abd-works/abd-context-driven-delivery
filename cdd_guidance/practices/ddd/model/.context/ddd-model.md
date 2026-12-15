# Domain Driven Design Model

*BoundedContextMap* reads text into bounded contexts and aggregates, the way the class model reads files and folders. A nested bounded context is a bounded context whose parent is a bounded context. Each bounded context holds one or more aggregates. When the text has no bounded context, the map has one bounded context and there is no folder for it; the aggregates sit in that context. A bounded context is a module. An aggregate is a module. Entity, value object, repository, domain service, specification, and factory are classes; a domain event and an invariant object are properties. An aggregate's root is an entity with `is_root` true. Markdown continues through a class card when the file has one, and stops at the class name when the file has only the name.

The graph (*Ddd*'s reading part, *DddReading* in `practices/ddd/reading/graph_reading.py`) reads a bounded context from each folder holding `.context/bounded-context.md`, through `BoundedContext.load_context_folder`, and a building block from each class Clean Engineering read whose DDD stereotype, or, in a folder that holds a domain, whose name gives it a DDD kind. Each building block is a *BuildingBlock* node that holds the class Clean Engineering read (through a *TacticalClass*): the class's own facts are the class's, and the tactical facts DDD's rules read are the block's, worked out from the class's operations; the class itself stays Clean Engineering's node.

Callers use the base nodes. The practice's formats (`Ddd(...).formats`: sketch, markdown, drawio) each name the map class that reads and writes that format; `parse` reads text into a `BoundedContextMap` and `render` writes one back. Every format subclasses `BoundedContextMap`, which holds the map's working operations (`context_at`, `aggregate_at`, `wire_events`, `has_class_cards`) and names the context type it reads into (`bounded_context_type`); each context type names the aggregate type it opens (`aggregate_type`), and a nested context is of its parent's own type. Every format reads into the base nodes and writes from them: an aggregate holds its building blocks as the cards they are (*DomainClass*) and answers its root card, its repository, and its members whichever format it was read from, so the markdown format writes a map read from a sketch or a drawing, and the sketch writes one read from markdown. Each text format keeps only its notation: markdown's *ContextSection*, *AggregateSection* and *CardSection*, the sketch's *SketchedContext*, *SketchedAggregate* and *SketchedCard*, and *AggregateLines*, an aggregate's own lines, which both write (cdr 0004). The draw.io map is itself Clean Engineering's draw.io diagram (`DrawIOBoundedContextMap(BoundedContextMap, DrawIOCleanEngineeringModel)`): it draws its contexts and aggregates as its own modules and renders itself; reading a drawing builds each cell as the cell type its style names (`kind=boundedContext;`, `kind=aggregate;`), and each cell reads itself into the map. The python and typescript formats are Clean Engineering's class models: the map writes itself into one as that format's own classes (`write_classes(model)`), so the format renders itself with no second copy, and reads one back (`read_class_model(model)`), each aggregate taking the classes its place names as the cards they are, with their own members; a markdown text with no aggregate is a plain class model, which `Ddd` hands to its Clean Engineering companion's own adapter. A card's stereotypes are the class's `stereotypes`, which the code channels write as decorators (`@aggregate_root`, `@AggregateRoot()`) and read back: a decorator with no arguments, or a `<<Mark>>` on the first line of the doc comment, is a stereotype, so Clean Engineering keeps no list of DDD's words. `stereotypes.KIND_OF_STEREOTYPE` is the one table of DDD's own words from that list — aggregate root, entity, value object, repository, domain service or service, domain event, specification, and factory — and the building block each names; a class marked `system` is another system's. `DomainClass.named` makes the card of the building block they name, the graph's building blocks read the same table through *TacticalClass*, and the tactical rules check `BUILDING_BLOCK_KINDS`. The DDD practice registers itself on `DomainNode`, the base of every DDD node, so the model never imports its practice. Where a class lives is its `module_path`, a Clean Engineering field (`["Customer | custom", "Customer Profile"]`), and an aggregate's integrations are dependencies of its root that carry the arc's fields as details (`Integration.as_dependency`, `Integration.kept_by`); the code formats write both in the class's doc comment and read them back.

```
bounded_context_map = MarkdownBoundedContextMap().parse(text)
```

# practices/ddd/model

- **Purpose:** Structure the software as DDD building blocks — bounded contexts, aggregates, and the stereotyped classes — so the model answers domain logic questions.
- **Seam (terms):** BoundedContextMap, BoundedContext, Aggregate, Integration, Entity, InvariantObject, ValueObject, Repository, DomainService, DomainEvent, Specification, Factory, DomainClass, MarkdownBoundedContextMap, SketchDddModel, DrawIOBoundedContextMap, AggregateLines
- **Dependencies (one-way):** practices/clean_engineering/model — Module, OoadClass, Property, Operation, CleanEngineeringModel; harness/graph — Graph, ModelChildren; practices/sketch_document — SketchOutline; harness/guidance — SketchLens

*Module*, *OoadClass*, *Property*, *Operation*, and *CleanEngineeringModel* belong to Clean Engineering; this model only extends or uses them.

## BoundedContextMap

+ BoundedContextMap()
	// empty until parse
------
+ contexts: list[BoundedContext]
	// composition — a context has no map outside this bounded context map
	// a nested bounded context is a bounded context whose parent is a bounded context
	// no context in the text: the map has one context, and that context has no folder
+ bounded_context_type: type
	// the format's context type, which names its own aggregate type
+ every_aggregate: list[Aggregate]
	// every context's aggregates, nested contexts included
+ every_context: list[BoundedContext]
	// every context, each before the contexts nested in it
----
+ aggregate_reached_by(integration: Integration): Aggregate | None
	// in the context the target names, its entity or its aggregate; with no such context, the aggregate by name
+ has_class_cards: bool
	// a domain model, whose aggregates hold classes, rather than a bounded context map
+ context_at(labels: list[str]): BoundedContext
	// the context a place's labels name, opened the first time, in bounded_context_type
+ aggregate_at(path: str): Aggregate
	// the aggregate a module path names, `Sales | custom/ShoppingCart`
+ wire_events(entries: list[str]): list[DomainEvent | None]
	// each `Event: emitted by [Producer](#producer); consumed by [A](#a), B` entry onto its producer's root
+ write_classes(model: CleanEngineeringModel, as_aggregate_view: bool = False): None
	// one module of model's own format per aggregate, named by its code_place; a drawing draws each repository inside its root's class
	-> Aggregate.write_classes_into(module, draws_repository_in_root)
+ read_class_model(model: CleanEngineeringModel): BoundedContextMap
	// each class's module_path, else the name of the module a drawing keeps it in, names its context and aggregate; classes with no place gather around the roots that hold them
	-> Aggregate.take_class(oclass)
	-> Aggregate.take_root_from_classes()
+ append_context(context: BoundedContext): None
+ holder_of(context: BoundedContext): BoundedContext | None
+ anchored(numbered: dict[int, str]): bool

## BoundedContext : Module

+ BoundedContext(name: str, sequential_order: int, graph: Graph | None = None)
	// a nested bounded context is a bounded context whose parent is a bounded context
------
+ owner: str
	// the heading text after |
+ label: str
	// the name, with the owner after | when it has one
+ contexts: ModelChildren[BoundedContext]
+ aggregates: ModelChildren[Aggregate]
	// composition — an aggregate has no context outside this one
+ aggregate_type: type
	// the aggregates this context opens, of its own format
+ every_aggregate: list[Aggregate]
	// this context's aggregates, then those of every context nested in it
+ enclosing_contexts: list[BoundedContext]
	// outermost first, ending with this context
+ context_file_lines: int
	// the lines in .context/bounded-context.md, so the graph node spans that file
+ module_path: str
	// each enclosing context's label, joined by `/`
+ notes: list[str]
	// why the context exists, as a sketch or a document notes it above its aggregates
+ module_name: str
+ module_notes: list[str]
	// the Clean Engineering module the context is built as, with its seam and constraint
+ group_notes: dict[str, list[str]]
	// the notes under each heading that groups aggregates
----
+ append_context(context: BoundedContext): None
+ append_aggregate(aggregate: Aggregate): None
+ aggregate_named(name: str): Aggregate
	// this context's aggregate called name, opened the first time in this context's aggregate_type
+ load_context_folder(folder: Path): None
	// the name is the title of .context/bounded-context.md, else the folder's name; its mappings are that file's `Local → Remote` lines
+ nest_in(holder: BoundedContext | None): None
+ mappings: list[ContextMapping]

## Aggregate : Module

+ Aggregate(name: str, sequential_order: int, graph: Graph | None = None)
------
+ root: Entity | None
	// the entity in this aggregate whose is_root is true
+ integrations: list[Integration]
	// an arrow that sits on the aggregate
+ group: str | None
	// the heading a sketch or a document groups the aggregate under
+ consumed_events: list[str]
	// the events it reacts to, which another aggregate's root emits
+ events: list[DomainEvent]
	// the domain events the root emits
+ members: list
	// what the root holds: its invariant objects; at model fidelity, the member cards
+ classes: list[DomainClass]
	// its building blocks, as their cards: the aggregate is a Module, and they are its classes
+ root_card: DomainClass | None
	// the card marked <<Aggregate Root>>, or made the root; none at bounded-context fidelity
+ repository: DomainClass | None
+ member_cards: list[DomainClass]
	// the entities and values the root composes
+ ordered_cards: list[DomainClass]
	// root, then its repository, then members — the one card order every format uses
+ drawn_members: list[str]
	// the members a map lists under the aggregate: what the root holds, without the root, prose, or operations
+ place_labels: list[str]
	// each enclosing context's label, then the aggregate's name: the module path of each class it writes
+ code_place: str
	// the place labels as one module name, joined by ` · ` (`joined_module_path`)
+ module_path: str
	// its context's module_path, then its name: `Sales | custom/ShoppingCart`
+ coded_blocks: set[str]
----
+ take_root(entity: Entity): None
	// the entity becomes the root, its only way in, and records this aggregate
+ open_root(name: str, members: list[str], emitted: list[str]): None
	// the root a document's or a drawing's lines name, with its members, operations, and the events it emits
+ take_drawn_root(members: list[str]): None
	// the root a map drawing shows: the aggregate's own entity, holding the members listed under it
+ take_root_card(): None
	// the <<Aggregate Root>> card becomes the root; each repository card collects it
+ take_class(oclass: OoadClass): None
	// a class read from a class model, held as the card it is; each dependency that keeps an arc is an integration
	-> DomainClass.from_code
	-> Integration.kept_by
+ read_arrows_across(homes: dict[str, Aggregate]): None
	// each labelled arrow a class drawing shows to another aggregate's class: a call by the operation it names, else an integration
+ take_root_from_classes(): None
	// once its cards are read: the relationships their types name, then the root card, else a root named after it
+ write_classes_into(module: Module, as_aggregate_view: bool = False): None
	// each card as module's own class, kept in the aggregate's place; the root depends on each class an integration reaches; drawn, the repository is folded into the root's class (OoadClass.fold), however the document writes it, and code keeps it a class of its own
	-> DomainClass.write_into
	-> Integration.as_dependency
+ take_words_from(earlier: Aggregate, drawn_in: dict[str, str]): None
	// keeps its own words and takes earlier's where it has none: sentence, group, consumed events, its root's and its cards'; drawn_in names the card each class of earlier is drawn inside, so a call to a repository is kept while an arrow reaches its root's card
+ load_root(): None
	// -> take_root(root)
	// -> root.load_invariant_objects()
+ drawn_on_aggregate_view(card: DomainClass): bool

## Integration

+ Integration()
------
+ context: str
	// the bounded context the arrow reaches
+ aggregate: str
	// the aggregate the arrow reaches
+ entity: str
	// the class the arrow reaches; a target that names one class names only its entity
+ held_by: str
	// the identity the aggregate holds that class by
+ direction: str
+ crosses: str
+ integration: str
+ pattern: str
	// Shared Kernel, Customer/Supplier, Conformist, Anticorruption Layer, Open Host / Published Language, or Separate Ways
+ FIELDS: tuple[str, ...]
	// pattern, direction, crosses, integration: the fields in the order an arc's lines write them under its target
+ PARTS: tuple[str, ...]
	// context, aggregate, entity, held_by: the parts of the target, each its own detail when a class model keeps the arc
+ target_name: str
	// the entity when the target names one, else the aggregate
+ target: str
	// the target as the arc's line writes it: the one writing of the `·` text
----
+ as_dependency(): Relationship
	// the arc as a class model keeps it on the root: a dependency on target_name, labelled by its pattern, with each
	// part of its target and each of its other fields as a detail
+ lines(): list[str]
	// `- target`, then each field it has, indented: what every text format writes under `Integrations:`
+ read_field(line: str): None
+ Integration.from_aggregate(target: Aggregate): Integration
	// an arc to target, named by its context and its own name
+ Integration.read_arcs(lines: list[str]): list[Integration]
	// each `- target` line opens an arc and the `key: value` lines under it fill it
+ Integration.targeting(text: str): Integration
	// the arc to `→ Context · Aggregate · Entity (by Identity)`, or to one class alone: the one reading of the `·` text
+ Integration.kept_by(dependency: Relationship): Integration | None
	// the arc a class model's dependency keeps, when its details name a part of the arc's target

## BuildingBlock : Node

A class Clean Engineering read, as the DDD building block it is in the graph (`graph_reading.py`). It holds the class
(`ooad_class`, through its *TacticalClass*); `get_fact` answers its own facts, then the class's, then the DDD nodes
around it, and it saves both.

+ BuildingBlock(practice: Ddd, tactical: TacticalClass, kind: str)
------
+ ooad_class: OoadClass
	// the class Clean Engineering read, which this building block is
+ peer_private_operations: list[str]
+ public_derive_operations: list[str]
+ delegating_operations: list[str]
+ identity_free_loads: list[str]
	// load, get, find, or fetch with no parameters that reads ambient state such as the session or request
+ named_for_its_kind: bool
	// the class's name follows the naming convention of the building block it is
+ public_operation_names: list[str]
+ lifecycle_operations: list[str]
	// the public operations that add to, find in, or remove from a collection
+ drives_a_screen: bool
	// it opens and shows, or its name is a screen's

*DddReading* is one read of a working copy into the graph that holds the DDD practice: bounded contexts, aggregates,
and a *BuildingBlock* for each class the Clean Engineering practice it extends read. A class's DDD stereotype always
names its building block; its name names one (`TacticalClass.inferred_kind`) only in a folder that holds a domain: one
a folder's `.context/bounded-context.md` covers, or one where a class carries a DDD stereotype. Elsewhere, such as a
toolkit folder whose `MarkdownRepository` or `AgentOperation` only ends like a building block, DDD makes nothing.
Each aggregate keeps the production classes in its folder that are no building block as its `bare_classes` fact,
leaving out test code, React screen modules, classes marked as another system's, and classes whose name says they are no
building block (a tier's `VoucherNode` or `VoucherClient`, a view, routes, an error);
`every-class-carries-ddd-stereotype` reports them. Each repository accesses the root its operations return, and each
root associates with every other root whose file its code links to, `// foreign [Name](../name/name.ts)` or an
integration's `--> [Name](...)`. Each *ContextMapping* a bounded context's file lists sits under that context and is
linked to the aggregates its sides link to, a folder or a domain model's heading; a side in plain words links to none.

## ContextMapping : DomainNode

How one bounded context maps to another: a `Local → Remote` line its `.context/bounded-context.md` lists, on the line it
sits on. *DddReading* adds each under its context (`mappedTo`) and links it to the aggregates its sides name (`local`,
`remote`), whether or not a pattern is applied; the LERN overlay reads none of the context's file.

+ ContextMapping(local: str, remote: str, line: int)
------
+ local, remote: str
	// saved facts: each side as the line writes it, alone or after its context (`Sales · cart`)
+ aggregate_names: dict[str, str]
	// the aggregate each side names: the last `·` part

## DomainClass : OoadClass

The base of every DDD class (`building_blocks.py`): a Clean Engineering class that is one of the domain's building
blocks, made with its name, its order, and its intent, and the card every format writes for it. A class whose
stereotypes name no building block is a plain *DomainClass*. Its members are read and written in Clean Engineering's one
class-card notation (*ClassCard* and *SketchFence*), with DDD's own options: no constructor line, the stereotypes in
their order, a repository drawn inside its root's card, and the invariants it lists.

+ DomainClass(name: str, sequential_order: int, intent: str = "")
------
+ tactical: TacticalClass
	// made once with the class: the one reading of which building block its stereotypes make it
+ invariants: list[str]
+ written_in_root: bool
	// a repository the document writes inside its root's card (`**Name** «Repository»`) rather than under its own `####` heading; every drawing draws it inside the root's card either way
+ is_root: bool
	// marked <<Aggregate Root>>, or made its aggregate's root
+ is_repository: bool
+ heading: str
+ plain_properties: list[Property]
	// what the class holds, not its events or invariant objects
+ reactions_taken_out: list[str]
+ names_left_alone: list[str]
+ code_left_alone: list[str]
----
+ take_words_from(earlier: DomainClass, drawn_in: dict[str, str]): None
	// keeps its own words and takes earlier's where it has none: invariants, intent, member notes, each operation's calls, a call to another aggregate kept while an arrow still reaches the card its class is drawn in
+ write_into(module: Module, place: list[str]): OoadClass
	// adds the card to module as that format's own class: its stereotypes, its intent, its members, and place as its module_path
+ DomainClass.named(name: str, stereotypes: list[str]): DomainClass
	// the empty card of the building block its stereotypes name: specification, value object, repository, domain
	// service (or service), factory, entity, or aggregate root (an entity); a plain DomainClass for none
+ DomainClass.from_heading(heading: str): DomainClass
+ DomainClass.from_code(oclass: OoadClass): DomainClass
	// the card a class read from code or a class drawing is, holding its own members and intent, without its constructor
+ written_everywhere(change: NodeChange): None
+ references_renamed(format: str, old: str, new: str): None
+ {static} replayed_at(change: NodeChange, call: ToolCall): PersistentNode
+ reference_renamed(old: str, name: str): None

## Entity : DomainClass

+ Entity(name: str, sequential_order: int, member_lines: list[str] | None = None)
------
+ identity: list[Property]
	// the properties that keep this entity the same thing
+ aggregate: Aggregate | None
	// the aggregate this root is for. Set when is_root is true
+ invariant_objects: list[InvariantObject]
	// composition — properties with the invariant stereotype. These sub-objects change with this entity
----
+ load_invariant_objects(): None
	// each member line a document named under the root, once, as one of its invariant objects

## InvariantObject : Property

+ InvariantObject(name: str, sequential_order: int)
------
+ stereotype: str
	// invariant

## ValueObject : DomainClass

+ ValueObject(name: str, sequential_order: int)
	// no write operations and no setters: a change makes a new value
	// it clones as every class does (OoadClass.clone), members and stereotypes included

## Repository : DomainClass

+ Repository(name: str, sequential_order: int)
------
+ accesses: Entity | None
	// the entity in the model whose is_root is true
+ operations: list[Operation]
	// any of create, read, update, delete, and search. Not all of them
	// a search may appear more than once. Its name is search and what it searches

## DomainService : DomainClass

+ DomainService(name: str, sequential_order: int)
	// no state
	// an operation here is one no domain object can perform

## DomainEvent : Property

A fact one aggregate publishes and others react to, named in the past tense (*EventName*). Each edit is made in every place its document writes it, and in the code its aggregate's classes are declared in (*ClassInCode*).

+ DomainEvent(name: str, sequential_order: int)
------
+ producer: Aggregate | None
+ consumers: list[Aggregate | DomainService]
	// one or many
+ subject: Property
	// the state of the event. A domain event always has one
+ reactions_taken_out: list[str]
+ code_left_alone: list[str]
----
+ rename(name: str): DomainEvent
+ remove(): DomainEvent
+ set_payload(payload: list[str]): DomainEvent
+ moved_under(parent: PersistentNode, before: str = ""): DomainEvent

## ClassInCode

A building block or a domain event as the code of its aggregate declares it, before an edit of it (`class_in_code.py`): the class it is by, or none. Each edit is of its own kind, *ClassRenamedInCode*, *ClassRemovedInCode*, *ClassLinkedInCode*, *EventUnlinkedInCode*, *EventPayloadInCode* or *EventMovedInCode*, checked as it is asked for, so one refused writes no line. `DomainNode.edited_with_code` makes it with the document's own edit, and every file is put back when one cannot be written (*FilesOfEdit*) or would lose something a person wrote (*CodeKept*), so the domain model, the code and the knowledge graph say the same. What it leaves as a person wrote it, for that person to look at, the block's answer names (`left_alone`). This one, for an edit that changes no code, writes nothing.

------
+ files: list[str]
+ left_alone: list[str]
----
+ made(): None
+ written(): None

## CodeKept

A code file before an edit of a building block or an event writes it (`code_kept.py`). Each edit in code is checked against it: the file must still read in its language, and every word a person wrote must still be there but the names the edit takes out, with the lines that only declare or set them. Where a whole class is taken out or moved, its words are not looked at. Any other edit is refused (*CodeNotKept*).

------
----
+ check(after: list[str], taken: Iterable[str] | None = None): None

## CodeNotKept

The refusal of an edit that would leave a code file its language cannot read, or take out a word a person wrote there that the edit does not change (`code_kept.py`). It names the file and what would be wrong, and every file of the edit is as it was.

## ClassRenamedInCode : ClassInCode

The block called by a new name in the code: its class, each import of it and each use an import gives it, and each card of another model document that names it.

## ClassRemovedInCode : ClassInCode

The block taken out of the code: its class, with its decorators and its doc comment. Refused while other code imports the class or makes one, naming each file, since that code would no longer run.

## ClassLinkedInCode : ClassInCode

A factory, a specification or a domain service linked to another domain object in the code: the operation it makes, judges or works by takes that object, with the import of its type, every other line as a person wrote it. Taking an object out is refused while the block's code still uses it (*ClassNamesUsed*), naming each line. Each line of other code that calls an operation declared again is left for a person, and the answer names it.

------
----
+ made_on(card: DomainClass): None

## ClassNamesUsed

The names the code of a class uses on the lines that declare it (`class_names_used.py`), asked by an edit that would take away what they name: each line that names a class, and each line of an operation's body that reads one of its parameters. What a comment or a string says is no use. It reads a brace language.

------
----
+ naming(name: str): list[int]
+ reading(operation: Operation, parameters: list[str]): list[int]

## PythonNamesUsed : ClassNamesUsed

The names a Python class uses, read from its syntax tree, the types it writes as text among them.

## DescribedBlock

A factory, a specification or a domain service as the document that describes the domain writes it (`described_block.py`): its card, each card whose members name it and, for a domain service, the event map's reactions. Another block of its name, in another aggregate, keeps every place that may mean either, since the document says only the name there.

------
+ reactions: list[str]
+ cards_naming: list[str]
----
+ renamed(name: str, naming: set[str]): None
+ removed(): None

## WholeCard

The card of a class or an event in the document that describes the domain, from its heading to the next one, with every word a person wrote in it (`whole_card.py`). An edit that moves the card to another aggregate takes those words along; one that takes the card out has them named in its answer by *PersonsWords*, so nothing a person wrote is lost without being told.

------
----
+ written_plain(): None
+ words_put_back(): None

## EventMentions

Where an event's old name is still written once the event is renamed or removed (`event_mentions.py`). Made before the edit writes a line, it then reads every document that describes the domain, such as the model of another context that reacts to the event, and, when code declares the event, every file a class's rename looks in (*NamesLeft*), and tells each file with its lines, so no document keeps the old name without a person being told.

------
----
+ told(): list[str]

## PersonsWords

The words a person wrote in a document that describes the domain (`persons_words.py`): a card's description, a property's note or comment, the words beside an event's name in a list and the Notes cell of the event map, each apart from what a tool writes there. Read from the lines before an edit, it tells each line whose words the lines after the edit hold nowhere, so an edit that takes out a person's words names them in its answer.

------
----
+ told_gone(file: str, after: list[str]): list[str]

## EventUnlinkedInCode : ClassInCode

The event an aggregate reacts to no more. It changes no code, so it is refused while that aggregate's code still reads the event's class, naming each file, since the code would react to the event and the document say it does not.

## EventPayloadInCode : ClassInCode

The event carrying the properties of its card and no other: a field for each, its methods as they were. A constructor that only stores or declares the fields does so for the new ones; one a person wrote more in keeps what it does, and takes and sets the new ones too (*PayloadFields*). An event with no class yet is declared beside the aggregate's classes once it carries something (*BlockInCode*).

## PayloadFields

The fields of an event's class on the lines that declare it, and the constructor that gives them (`payload_fields.py`). Its language's own writer says what a constructor that only stores the fields looks like, so one a person wrote more in is told apart and kept, and given the new fields by *PayloadConstructor*. Each line left for a person to look at is found once the class is written: a constructor that sets a new field nowhere, and a line that still names a field taken off.

------
+ is_given_other: bool
----
+ carrying(card: DomainClass): list[str]
+ left_alone_in(lines: list[str]): list[int]

## PayloadConstructor

The constructor of an event's class that a person wrote more in (`payload_constructor.py`). A field the event carries from now on is taken after the last one it takes and sets the same way, and set on the line after that one's, or declared by the parameter where a TypeScript constructor declares the others so; every other character stays. Where no field is set that plainly, or its language could not read the result, it stays as it was and the answer names it.

------
+ text: str
----
+ taking(name: str, parameter: str): str | None

## TypesToImport

The types an edit of a building block or an event puts in its code that no file of the project gives it (`types_to_import.py`). A TypeScript file does not compile until a person imports each, and Python fails where something asks for the type, so the edit's answer names the file, the line and the type. A type the code named before the edit is not told.

------
----
+ unimported(path: str): list[str]

## UnmarkedClass

The class that has a building block's or an event's name in the code of its aggregate while nothing marks it as one: no decorator, and no name the naming convention reads (`unmarked_class.py`). A read joins the block to no such class, so an edit of the block is made in the document alone, and its answer names the class, its file and line, and the decorator to give it. Code written for the block would declare its name a second time.

------
+ told: list[str]
----
+ {static} of(block: Node): UnmarkedClass | None
+ {static} left_without(aggregate: Node, name: str): list[str]
+ told_of(undeclared: str): list[str]

## EventMovedInCode : ClassInCode

The event published by another aggregate: its class in the code that declares that aggregate's classes, each import of it written again (*BlockClassMove*). Refused when no code declares one, since a read would put the event back in the aggregate whose folder its class stayed in.

## EventName

The name an edit gives an event (`event_name.py`): a fact in the past tense, such as `OrderPlaced`, that no other aggregate of the same document publishes, since each aggregate that reacts to an event names it alone. Any other name is refused before a line is written (*AggregateRuleBroken*).

------
+ tells_a_fact: bool
----
+ checked(): EventName

## Specification : DomainClass

## Factory : DomainClass

## BlockInCode

A new building block of an aggregate as the code that declares the aggregate's classes declares it (`block_in_code.py`): its class, after the last class that file declares of the aggregate, as the code's language writes a class, its stereotypes its decorators and the aggregate's place its doc comment. Each type and decorator the file does not have is imported with it, and it is exported beside exported classes, so the file still loads. A factory, a specification, a domain service or an event that carries something is declared in that code as a tool adds it, so the domain model never holds a block its code lacks.

------
+ code: str
----
+ declared(card: DomainClass, place: list[str]): None
+ checked(): BlockInCode

## DecoratorImports

The imports a Python file of an aggregate's classes has of their decorators (`decorator_imports.py`). A new class is marked with a decorator from the module that gives the others; when that module, a file of the project, has no such decorator, the add is refused before a line is written, since the file would not load.

------
----
+ needed_by(name: str, lines: list[str]): list[str]

## BlockClassMove

A building block's class moved with its card to the code that declares the classes of another aggregate (`block_in_code.py`): its class and decorators as they stand, the `Module:` line of its doc comment naming the aggregate it joins, and each import of it written again (*ClassMove*). A read joins a block to its aggregate by the folder of its code, so a card moved without its class would be read back under the aggregate it left; a move to an aggregate no code declares is refused before a line is written.

------
+ files: list[str]
----
+ checked(): BlockClassMove
+ made(left: list[str], joined: list[str]): None

## DomainNode

A node of the DDD model (`building_blocks.py`): what every context, aggregate and building block shares as it is edited. An edit of the document that describes the domain is written there whole, and each file one edit writes is kept with the others, so they all hold it or none does.

------
+ imports_missing: list[str]
----
+ files_together(others: list[str]): FilesOfEdit
+ parent_at(path: str): PersistentNode
+ edited_with_code(operation: str, edit: Callable[[DescribedSections, int], None], in_code: ClassInCode, taken: Callable[[], None] | None = None): None

## MarkdownBoundedContextMap : BoundedContextMap

The `markdown` format.

+ MarkdownBoundedContextMap()
------
----
+ parse(text: str): MarkdownBoundedContextMap
	// fills this map and returns it
+ render(canonical: BoundedContextMap | None = None, previous: str | None = None): str
	// writes the map it is given: each context's own lines, then the event map
+ save(): str
	// this map, as render writes it
+ holds_classes_only: bool
	// the text named no aggregate: a plain class model
- _read_contexts(): None
	// each `## Context | owner` heading in turn; the context reads the lines under it, then the event map is wired
	-> ContextSection.read

## ContextSection

A context's `## Context | owner` section in markdown (`markdown/nodes.py`): what it is, its `> ` notes, its module, the
`*Group*` headings that group its aggregates with their notes, and each aggregate's section. It reads into and writes
from the base *BoundedContext*, so a context read from any format writes as markdown.

+ ContextSection(context: BoundedContext)
------
----
+ read(lines: list[str]): None
	// its own lines: notes, module, group headings, and each aggregate, which reads its own section
	-> AggregateSection.read
+ lines(): list[str]

## AggregateSection

+ AggregateSection(aggregate: Aggregate)
------
----
+ read(lines: list[str]): None
	// each `####` card section, then the aggregate's own lines
	-> cards_of
	-> AggregateLines.read
+ lines(): list[str]
	// what it keeps true, its cards in ordered_cards order or its root line and members, then its arcs and events

## CardSection

A building block's `####` card in markdown (`markdown/class_cards.py`).

The cards a `####` section writes are read by the function beside it, `cards_of(section: list[str]): list[DomainClass]`:
the section's own card, then the repository a `**Name** «Repository»` line writes inside it, each read by its own
*CardSection*.

+ CardSection(card: DomainClass)
------
----
+ read_body(body: list[str]): None
	// its members in the class-card notation, then the invariants its **Invariants** lists
+ lines(): list[str]

## EventMapSection

The `## Event map` section of a domain document, written as a list or as the table of `templates/tactics.md` (`markdown/event_map.py`): each event, the aggregate that emits it and those that react to it, joined by the links an entry writes to their headings. An edit writes again only the entries it changes, so the section keeps the shape and the other columns a person gave it; the first event of a document that has no event map begins one. A change to an entry that names its aggregates in words is refused (*EventMapInWords*).

------
+ entries: list[str]
----
+ line_of(name: str): int | None
+ joined(events: list[DomainEvent | None], aggregates: list[Aggregate]): None
+ reacting_by_name(events: list[DomainEvent], aggregates: list[Aggregate]): None
+ lines(events: list[DomainEvent], aggregates: list[Aggregate]): list[str]
+ refuse_reaction(name: str, reacting: Aggregate): None

## EventMapInWords

The refusal of an edit that changes what a line of the event map says while that line names its event or an aggregate in words, without a link to its heading (`markdown/event_map.py`). It names the line and gives it written with its links, so the edit can be made again.

## CardNodeLines : HeadingNodeLines

The lines of one building block's card in a document (`card_node_lines.py`), up to the next card or the aggregate's own arcs and events. The `**Name** «Repository»` line that opens a repository inside its root's card is a heading one level below the root's: an edit of the root's own lines leaves the repository's, one that moves the root or takes it out takes them along, and an edit of the repository writes only its own.

------
----
+ moved_before(other: Node): bool

## AggregateLines

An aggregate's own lines, as markdown writes them under its `###` heading and a sketch inside its fence
(`aggregate_lines.py`): what it keeps true, its root line and members, its arcs under `Integrations:`, and its events.

+ AggregateLines(aggregate: Aggregate)
------
----
+ read(lines: list[str]): None
	// then the root card, when it holds cards, becomes the root
	-> Aggregate.open_root
	-> Aggregate.take_root_card
+ integration_lines(): list[str]
	// the arcs under `Integrations:`, the root's events under `emits events:`, the events it reacts to under `consumes events:`

## EventList

The entries an aggregate writes under `emits events:` or `consumes events:` (`event_list.py`), each read by its event's name alone, whatever words, bullet or comment stand beside it. A rename changes the name and an entry taken out takes its own words, so every other entry stays as the person wrote it.

------
----
+ renamed(old: str, name: str): None
+ lines(names: list[str]): list[str]

## SketchDddModel : BoundedContextMap

The `sketch` format: the `domain driven design:` section of an integrated sketch.
------
----
+ parse(text: str): SketchDddModel
	// where each context starts, the prose it skips, and the event map; each context reads its own lines
	-> SketchOutline.body_for
	-> SketchBoundedContext.read_sketch_lines
+ render(canonical: BoundedContextMap | None = None, previous: str | None = None): str
	-> SketchedContext.lines

## SketchBoundedContext : BoundedContext

A context read from a sketch (`sketch/sketch_nodes.py`); its aggregate_type is *SketchAggregate*.
------
----
+ read_sketch_lines(lines: list[str]): None
	// its lines of a sketch: holders, entities, notes, and each aggregate's fences
	-> SketchAggregate.take_sketch_line
	-> SketchAggregate.load_sketch

## SketchAggregate : Aggregate

------
+ sketch_fences: list[tuple[str, list[str]]]
	// the entity fences a sketch lists under the aggregate
----
+ take_sketch_line(raw: str): None
+ load_sketch(): None
	-> SketchedCard.read
	-> AggregateLines.read

## SketchedContext

A context of any format as a sketch writes it: its heading, notes, module, then each aggregate under its holder.

+ SketchedContext(context: BoundedContext)
------
----
+ lines(): list[str]
	-> SketchedAggregate.lines

## SketchedAggregate

+ SketchedAggregate(aggregate: Aggregate)
------
+ holder: str | None
	// its own name when its root card is named apart, else its group
----
+ lines(): list[str]

## SketchedCard

A building block in a sketch's entity fence: its members, its operations with their calls, then its invariants.

+ SketchedCard(card: DomainClass)
------
----
+ lines(): list[str]
+ SketchedCard.read(heading: str, lines: list[str]): list[DomainClass]
	// the card, then the repository the fence's `repo:` names; a *SketchFence* reads the fence onto the card

## DrawnBoundedContextMap : BoundedContextMap

The map drawn as Clean Engineering modules (`drawn/drawn_map.py`), shared by the draw.io and whiteboard formats. A bounded
context and an aggregate are modules and the building blocks are classes, so the map is Clean Engineering's drawing,
with its layout and its arrow routing; DDD keeps no layout of its own. The bounded context map is the modules view: each
context a module, each aggregate a module nested in its context's (named by its `module_path`, `Sales |
custom/ShoppingCart`) listing its `drawn_members`, and each integration a dependency arrow named by its pattern. At model
fidelity the aggregate view is the class view: the map writes its cards into its own modules (`write_classes`, drawing
each repository inside its root's card, below the root's operations), each card a class with its stereotypes, kept in
the module its place names, with a dependency arrow where an operation calls into another aggregate, landing on the
card the called class is drawn in, and from the root along each integration.

------
+ context_cell_type: type[ContextCell]
+ aggregate_cell_type: type[AggregateCell]
	// the format's own cell types, each in front of the format's module class
----
+ draw(source: BoundedContextMap): None
	// aggregates with class cards (model fidelity): the class view; otherwise the modules view, drawn as its own modules
	-> BoundedContextMap.write_classes
	-> BoundedContextMap.aggregate_reached_by
+ read_drawing(): DrawnBoundedContextMap
	// a drawing with classes reads through read_class_model, taking each class's place from its module; otherwise each cell reads itself into the map, then each draws its integrations
	-> BoundedContextMap.read_class_model
	-> MapCell.read_into
	-> MapCell.read_integrations_into

## MapCell

A module on a drawn map that reads itself back into the map. *ContextCell* is a bounded context: a module named by the
context's `module_path`, whose purpose line is `bounded context`, read back as the context its path names.
*AggregateCell* is an aggregate: a module nested in its context's module, whose purpose line is `aggregate`, that lists up
to ten of the aggregate's `drawn_members`, where Clean Engineering's module lists six seam terms; it reads itself back as
the aggregate its path names, with the root its members show, and each arrow it draws as an integration
(`Integration.from_aggregate`).
------
----
+ read_into(drawn: BoundedContextMap): None
+ read_integrations_into(drawn: BoundedContextMap): None

## DrawIOBoundedContextMap : DrawnBoundedContextMap, DrawIOCleanEngineeringModel

The `drawio` format. Its cells are *DrawIOContextCell* (*ContextCell*, *DrawIOModule*) and *DrawIOAggregateCell*
(*AggregateCell*, *DrawIOModule*); each cell's style names its kind (`kind=boundedContext;`, `kind=aggregate;`), which
Clean Engineering's reader builds back into the cell type through `module_cell_types`.

Its aggregate view is drawn by *AggregateViewDiagram* (its `class_diagram_type`, a Clean Engineering
*ClassDiagramWriter*) on one page by *AggregateViewPage* (a *ClassDiagramPageWriter*): each aggregate's cards are laid
out together by the shared card placement, a container titled with the aggregate's name is drawn round them, and the
aggregates of one bounded context sit side by side in a larger container titled with the context's label (`Ordering |
custom`); the containers' styles name their kinds as the map's cells do. The containers lie behind the cards on the
page itself and carry no class title, so every card keeps its place on the page, the shared router and layout scanners
measure it where it stands, and the reader reads each card by the module its style names and nothing from a container.
------
----
+ parse(text: str): DrawIOBoundedContextMap
	-> DrawIOCleanEngineeringModel.parse
	-> DrawnBoundedContextMap.read_drawing
+ render(canonical: BoundedContextMap | None = None, previous: str | None = None): str
	-> DrawnBoundedContextMap.draw
	-> DrawIOCleanEngineeringModel.render

## WhiteboardBoundedContextMap : DrawnBoundedContextMap, WhiteboardCleanEngineeringModel

The `claude_artifact` format, a whiteboard of the same map as a Clean Engineering board: *WhiteboardContextCell* a section (`context.`),
*WhiteboardAggregateCell* a module nested in it (`aggregate.`).

## Clean Engineering conversion

A code file is a Clean Engineering class model. `BoundedContextMap.write_classes(model)` writes the map into the format's own model: each aggregate a module of that format named by its place (`Context | owner · Aggregate`), each card a class of that format that keeps its stereotypes and has the aggregate's place labels as its `module_path`. The format renders that model as itself, so the map is copied once, into the format, as every format copies the model it writes; a code class writes its module path as its doc comment's `Module:` line, and the dependencies that carry details as `---<<pattern>>--> Target` lines with their details under them (Clean Engineering's `DocComment`). `read_class_model(model)` reads one back: each aggregate takes its classes as the cards they are, holding the classes' own members and intent, and the arcs their dependencies keep as its integrations. Each class carries the relationships its properties' types name, a dependency on each class of another aggregate its operations call (named by the operation), and the root a dependency on each class an integration reaches (the arc whole, `Integration.as_dependency`), so the draw.io class view draws them. A class with no module path takes its place from its module's name, which is where a diagram keeps it.

Each format's `parse` reads its contexts into the map, and each context reads its own lines into its aggregates. `Aggregate` knows its root: the `Entity` whose `is_root` is true, and that entity records the aggregate. `Entity` loads its invariant objects; an invariant object is a property with the invariant stereotype, and it changes with the entity. A format's entity reads its own invariant objects (`load_invariant_objects`).
