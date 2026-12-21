# Class model

*CleanEngineeringModel* is one class model that every format reads and writes: modules holding classes, each with properties, operations and their parameters, and the relationships its properties name. A nested module is a module whose parent is a module. Every node is a graph node (*ModelNode*), so the same objects the formats build are the nodes the graph holds.

A format is one subclass of *CleanEngineeringModel*: markdown, JSON, sketch, Python, TypeScript, JavaScript, Java, and draw.io. Each format meets harness/guidance's format contract (*FormatAdapter*, which *CleanEngineeringModel* extends): it reads text with `parse(text, file)`, which fills the format model itself and returns it, opens a file with `read_file(path, project)`, and writes with `render(canonical, written)`, *Written* holding the file as it is now: the format model becomes the canonical model once through `translate_from`, as its own subclasses of the modules and classes, then writes itself. A caller reading a file reads its text and hands it to `parse`; there is no second way in. A member written as a model line, `save(cart: Cart): Receipt` or `identity: Identity`, is read by `Operation.from_signature` and `Property.from_signature`, which every format that writes such lines uses.

One format's model becomes another's through `translate_from(source)`: each node copies what it says itself (`update_self`), then matches the source's children to its own by name, else by order, and builds each new child in its own format through `load_module`, `load_class`, `load_property`, `load_operation`, or `load_parameter`.

Callers use the base nodes. The practice picks a format by name from `CleanEngineering(...).formats`. A class's bases and stereotypes are part of what it says itself, so every format writes and reads them and `update_self`, `clone`, and `as_record` copy them. Text a format cannot read raises *UnreadableSource*; the graph read records each such file on its folder, where the `source-parses` rule reports it.

*CleanEngineering* (`practices/clean_engineering/clean_engineering.py`) holds its reading part, a *GraphReading* (`practices/clean_engineering/reading/graph_reading.py`), which says what the graph reads from the practice. When `Graph.load_working_copy`, `Graph.load_files`, or `Graph.refresh` reads files, `Graph._read_working_copy` in `harness/graph/working_copy.py` asks each practice the graph holds to read, in dependency order. *CleanEngineering* reads each source file with the class model of its language, which it finds among its practice's formats by the file's extension (`formats.for_file`, which every practice has), and adds each folder as a *Module* that holds its *ModuleContext* (`module.source_facts.load_folder`), and each class, property, operation, and parameter the parser built, as nodes. The parser keeps the file's text on its module and the lines each class and operation spans on that class's and operation's source facts (`source_facts.take_lines`), so `ClassSourceFacts.load` and `OperationSourceFacts.load` read no file again; each assigns the facts to the fields its class or operation declares. Only a class read from code, a *CodeClass*, declares the measures of its code and makes a *CodeClassSourceFacts* that fills them; a class a model document describes has none of them, so no rule that measures code measures it. Each folder owns the folders under it and depends (`dependsOn` edges) on the folders its files import from; it keeps the classes each of its production files imports, re-exports, or reaches as `module.Class`, each with the module it names it from, by the file's path (`imported_classes_by_file`), so a refresh that reads a file again replaces only that file's references. A getter is the operation its class shows as a property, so its node is that property (`Operation.is_property` makes its kind `Property`), typed by the type it returns (`value_type`); an operation's parameters are the *Parameter* nodes its `hasParameter` edges lead to (`parameters_of`, in `class_graph.py`), which every rule and BDD read. The practice's operations and properties are indexed once by name after each read, with its classes, in the reading's *CodeIndex* (`reading.code_index.members_named`, `classes_named`), so the type linking, every rule, and every practice that links to the code ask one index. Once every class is linked, *ComparedFacts* (`model/compared_facts.py`, with `folder_facts.py`, `class_facts.py`, and `operation_facts.py`) records on each node the facts that compare it with the rest of the graph, so every rule reads facts and compares them with its limit and none works anything out across nodes when it checks: it reads every node the practice holds, those read now and those a refresh kept, through their saved facts and the graph's edges, so a refresh records them again over the whole practice and a graph read back from `graph.json` holds them as saved. Its parts are *ProductionClasses* (the production classes read from code by name, leaving out each class a model document describes, each a *ProductionClass* that answers its own operations, fields, bases, and kind) and the recorders that compare them (*ComparedFact*: *ServicesTakingDataBags*, *CopiedModels*, *PassThroughClasses*, *DomainExtensions*, *BuiltCollaborators*; *FolderImportCycles* on modules and folders), *ImportCycles*, and *NearCopies*. On each module, and on each package no module holds, it records the imports that close a cycle between modules (`import_cycles`; a package only organizes the inside of the nearest module above it, *ModuleOwners*, so what it imports is that module's and a cycle inside one module, between its files or its packages, is never recorded); on each folder the folder its classes only forward to (`forwards_to_module`); on each module the sibling modules it imports (`sibling_modules_imported`) and the classes of its whole subtree — its files, its packages, and its nested modules, each nested module measured again on its own — with the class definitions that leave it, each import resolved to the definition it names (`subtree_class_count`, `public_classes` by `file:Name` with the routes that reach each: `named` with the folders, `registered` with the registry, `published`; `public_class_count`, `private_class_count`), and their operations (`operations_total`, `operations_public`, `operations_private`, `seam_operations`); on each production class the data bags it takes (`data_bags_taken`), what it copies of another class (`copied_fields`, `copied_references`), the class it only forwards to (`forwards_to`), the domain it extends from another package (`extends_domain`), and the collaborator its constructor builds (`constructs_collaborator`); and on each operation the body it copies (`duplicate_of`, `near_copy_of`) and whether the failure it raises without a message writes its own (`exception_gives_own_message`). Each read is a *CodeRead* (`code_read.py`) made for that read, with the folders it takes (*CodeFolders*), the class names outside an edited-file scope (*OutsideScope*), which the root keeps with those of the files in no folder (`imported_classes_outside`), and the class nodes it adds and links (*ClassNodes*), so nothing one read finds stays on the practice. A class a model document describes is one node with the class the code of the module the document describes declares under its name (*DescribedClasses*, `ClassNodes.join`): the code's node keeps the document's card as its place in markdown (`Node.written_at`), takes the document's facts the code does not record, and holds each member only the document declares, at the model fidelity; a class no code declares is added at its card, under the folder the document describes, else the practice's root (`ModelDocuments.holder_of`), where `ooad-class.new_class_after` puts a class added beside any card of the document too, whichever folder the code of the class beside it is in; and one two files of its module declare stays a node of its own, since a document names no file. A class of test code stands under its file's name in its module's path (`GraphReading.file_in_path`, which `Node.path_by` asks of each node's practice: `shop/output-spec/fidelity` for `_Fidelity` in `shop/output_spec.py`), so a spec's classes never take the path of the module's class of their name, nor of another spec's: a path leaves out the underscore, Python's way of writing private, to join a card's `- tidy()` to the code's `_tidy` (card 2d132380adab). It then reads every `.context/*-model.md` in scope with the format the practice names for its model documents (`model_document_format`, its markdown format) and keeps the class model each one describes in the reading part's *ModelDocuments*, which answers `reading.model_documents.described_member(owner, name)`: the operation or property a model document describes, so a realization follows the model's interactions without a second copy of any member in the graph. A graph read back from `graph.json` reads the documents under its source root the first time it is asked (`model_of`). DDD reads after Clean Engineering and sees its classes as building blocks.

Every link a class diagram's card carries comes from the knowledge graph. In a session, a render to `drawio` or `claude_artifact` (formats that mix in *DrawsClassLinks*: a drawing of a model document, of module cards, of code, or of a folder of them) makes the session graph current and draws the model *GraphClassModel* (`reading/graph_class_model.py`) makes of the files: for one model document, a copy of the model *ModelDocuments* holds for it (`model_of`), each class tied to its node by the line its card starts on, the place the node keeps of it in that document, never by its name; for module cards, the modules view they write, each card read on its own, so every module it heads is tied to the folder node described in that card (`CARD_FACT`) by the card's place, never by the module's name; for code, the classes the code's nodes hold, with their properties, operations and parameters. A modules view's box links to its module card (`Module.node_place`, `DiagramModule.drawn_from`), as a class card links to its class. `MODEL_DOCUMENT_ENDING` (`base_class_model.py`) is the one name ending of a model document, which the reading and the drawings import. Each class carries the place its node gives it (`OoadClass.node_place`, a *LinkTarget*): its heading in the model document that describes it, else the line of the code that declares it. *ClassModelLinks* writes that place as the card's link, from the diagram's folder or where the checkout's origin shows it; a class with no place is drawn without a link and the render's `unlinked` names it. A diagram drawn in a worker process is handed, for a model document or module cards, the place of each card by its line (*CardPlaces*) and of each module in the order the text holds them, and reads the text as the reading does; for code, the model in JSON, which keeps each class's `place`.

```
model = CleanEngineering().formats["markdown"]().parse(text)
python = PythonCleanEngineeringModel().render(model, previous)
```

# practices/clean_engineering/model

- **Purpose:** One class model for every format. Callers see the base nodes; a format only differs in how it reads and spells its text.
- **Seam (terms):** CleanEngineeringModel, UnreadableSource, Module, OoadClass, Property, Operation, Parameter, Relationship, CodeBody
- **Dependencies (one-way):** harness/graph (*ModelNode*, *ModelChildren*, *Graph*), practices/sketch_document (*SketchOutline*), harness/guidance (*SketchLens*), practices/clean_engineering/model/drawio (*DrawIOCleanEngineeringModel*)

*ModelNode*, *ModelChildren*, *Graph*, *SketchOutline*, and *SketchLens* are owned by the modules above; this model only uses them. The draw.io format — *DrawIOCleanEngineeringModel*, *DrawIOModule*, *DrawIOClass*, and its *DrawIOImportedClass* — is modelled in [drawio-model.md](../drawio/.context/drawio-model.md).

## UnreadableSource : ValueError

A source file its language cannot read, such as Python that does not parse. Reading it as an empty or partial model would drop its classes from every check without saying so.

## OoadNode : ModelNode

`model/ooad_node.py`, beside the members and the classes that build on it, so `base_class_model` imports `property` and `operation` and neither imports it back. The practice's module registers itself on it (`OoadNode.practice_class = CleanEngineering`), so a node finds its practice without importing it.


+ OoadNode(name: str, sequential_order: int, graph: Graph | None = None)
------
+ name: str
+ sequential_order: int
----
+ translate_from(source: OoadNode): None
	Invariant: source has the same semantic type as this node, else TranslationError
	// update_self, then each child list reconciles itself with the source's
	-> update_self
	-> reconcile_children
+ update_self(source: OoadNode): None
	// each node copies what it says itself, not its children
+ reconcile_children(source: OoadNode): None
	// each child list this node holds becomes the source's: ModelChildren.reconcile(source children, the load_* that builds a child in this format)
	-> ModelChildren.reconcile
+ declares(member: OoadNode): bool
	// only a class declares members: an operation's or property's owner is the class that declares it

## TranslationError : Exception

Raised when `translate_from` is given a node of another semantic type.

## CleanEngineeringModel : OoadNode

+ CleanEngineeringModel(name: str | Graph = "", sequential_order: int = 1, graph: Graph | None = None)
	// opened on a graph: a model named `model` whose nodes live on that graph
------
+ modules: list[Module]
	// composition — a module has no model outside this class model
----
+ is_modules_view: bool
	// property: modules only, no class carries a member or a drawn relationship
+ parse(text: str): CleanEngineeringModel
	// every format reads its own text
+ save(): str
	// the member the class owner describes as name; an operation before a property of the same name
+ every_class(): list[OoadClass]
	// every class in every module, nested modules included, in module order
+ clone(): CleanEngineeringModel
+ as_record(): dict
+ load_module(source: Module): Module
	// a new module in this format, for translate_from

## Module : OoadNode

+ Module(name: str, sequential_order: int, graph: Graph | None = None)
------
+ description: str
+ seam: str
+ seam_terms: list[str]
+ dependencies: list[str]
+ constraint: str
+ preamble: CodeBody
	// the code above the first class as read: imports and constants. Empty outside code
+ modules: list[Module]
	// composition — a nested module is a module whose parent is a module
+ classes: list[OoadClass]
	// composition — a class has no module outside this module
----
+ path_parent: str | None
	// property: the module path that holds this one; None at the top
+ external_deps(): list[str]
	// dependencies other than the module's path parent
+ public_terms(): list[str]
	// seam terms, or the class names, or the seam string
+ load_module(source: Module): Module
+ load_class(source: OoadClass): OoadClass
	// a new class in this format, for translate_from
+ load(): None
	-> load_modules
	-> load_classes
+ source_text: str
	// the text of the file this module was read from, kept by its parser
+ imported_classes: list[ClassReference]
	// the classes its code imports, re-exports, or reaches as module.Class, each with the module it names it from
+ << composition >> source_facts: ModuleSourceFacts
	// made once: what the file and the folder it was read from say
+ import_targets(file: Path, root: Path): list[str]
	// root-relative paths of the relative script imports; a PythonModule reads its own from its syntax tree
	-> ScriptImports.targets
+ documentation: str
	// the doc strings and comments of the file it was read from; only a Python module's is read, from the syntax tree it keeps
+ clone(): Module
+ as_record(): dict

## ModuleSourceFacts

What the file and the folder a module was read from say (`base_class_model.py`), which the module makes once and keeps (`module.source_facts`).

+ ModuleSourceFacts(module: Module)
------
----
+ take_lines(text: str): None
	// keeps the file's text on the module, and gives each class the lines it spans
	-> ClassSourceFacts.take_lines
+ load(file: Path, root: Path): None
	// the graph facts the file it was read from gives: its imports, the class names it imports, and the classes that share it.
	// The graph keeps each class apart from its module, so the module gives each class its peers' names
	-> Module.import_targets
	-> ScriptImports.class_names
+ load_folder(folder: Path): None
	// keeps the graph facts a code folder's context files give as the module's own
	-> ModuleContext.folder_facts
+ take_public_sources(sources: list[Module]): None
	// how many public source files the folder holds, and whether their documentation carries internal design notes
	-> Module.documentation
	-> PublicSources.internal_notes

## OoadClass : OoadNode

+ OoadClass(name: str, sequential_order: int, intent: str = "")
------
+ intent: str
+ stereotypes: list[str]
	// the UML stereotypes the class carries, as words: Aggregate Root, Value Object
	// code writes each as a decorator with no arguments (@aggregate_root, @AggregateRoot()); a language without decorators marks <<Aggregate Root>> on the first line of the doc comment
+ properties: list[Property]
	// composition
+ operations: list[Operation]
	// composition
+ concepts: list[Concept]
	// composition. The concepts its members serve, in the order each first comes; none when its members serve one concept or none
+ relationships: list[Relationship]
	// read from the properties that have one. The class does not store this list
+ collaborators: list[str]
+ line: int | None
+ end_line: int | None
+ bases: list[str]
	// the classes it extends or implements, as its declaration names them
+ peer_names: list[str]
	// the other classes in the same source file
+ composes_peers: bool
	// an Entity or Aggregate Root builds the peers it owns; derived from its stereotypes
+ module_helpers: list[list]
	// the module's private functions only this class calls
+ << composition >> source_facts: ClassSourceFacts
	// made once: the lines it spans and the facts they give; a class read from code makes a CodeClassSourceFacts
+ bold_interaction_lines: list[int]
+ bold_invariant_lines: list[int]
	// the bold Interaction and Invariant bullets its markdown card writes, by line in the card; filled when its source facts load
+ << composition >> arrows: ClassArrows
	// made once: where each relationship drawn from it lands
----
+ held_fields: dict[str, str]
	-> ClassSourceFacts.held_fields
+ declared_bases(known_names: list[str]): list[str]
	// its bases, then the I{Class} contract it implements when known_names hold one
+ load_property(source: Property): Property
+ load_operation(source: Operation): Operation
+ concept_named(name: str): Concept
	// the class's concept of that name, whatever its case, made the first time a member a format reads names it, so every format's reader makes the same concepts
+ clone(): OoadClass
+ as_record(): dict
+ move_to(to: str): OoadClass
+ {static} replayed_at(change: NodeChange, call: ToolCall): PersistentNode
+ refused_before_logging(edit: str, arguments: Mapping[str, Any]): None
	// an edit of its concepts, relationships or invariants the class its own file writes would not take is refused before the change log keeps it
	-> PersistentNode.refused_before_logging(edit, arguments)
- _declared_in_own_file(name: str, description: str): bool

## ClassArrows

Where each relationship drawn from a class lands (`base_class_model.py`), which the class makes once and keeps (`oclass.arrows`).

+ ClassArrows(oclass: OoadClass)
------
----
+ place(relationship: Relationship): None
	// puts the relationship on every property whose type names its target; a dependency joins the class's dependencies. Inheritance is not a property relationship
	-> FieldArrow.take
+ depend_on(target: str, label: str): None
	// what the class does to target at run time, labelled by the interaction; the same pair and label once

## ClassMove

A class moved to another code file (`ooad-class.move_to`): its declaration with the imports its lines read, every import of it rewritten, its card taken to the model document of its new folder, and the files read into the graph again (class_move.py).

------
+ target: str
+ changes_nothing: bool
+ files: list[str]
+ path_given: str | None
----
+ checked(): ClassMove
+ made(): Node | None
+ {static} goes_to(file: str, to: str, name: str): bool
- _folder_path(folder: str): str

## MemberPlace

Where a member of a class goes in its code once the class's card groups it under a concept (`ooad-class.group_member`): after the last member of the same kind in its concept group that the code already declares, so each language keeps its order, fields together, the constructor first, public operations before private ones. None when the code declares no other member of the group of its kind, and the code is then left as it is (member_place.py).

+ MemberPlace(card: OoadClass, code: MemberLines)
------
----
+ after(name: str): Operation | Property | None

## MemberAlreadyHeld

A member was added to a class that holds one of its name already; nothing is written. It names the line that declares the member, so the caller can read it and declare it again (base_class_model.py).

## MemberInherited

A member was added to a class that inherits one of its name from a class it extends; nothing is written, since the member added, a declaration with no body, would hide the one inherited as the program runs (issue 270). It names the class that declares the member and its line, where it is changed, or overridden with a body written by hand (base_class_model.py).

## MemberNotRenamable

A member was renamed to the name another member of its class has already, or to the path one has, `check_in` for `_check_in`, whether the rename is a tool's call or the change a hand edit logged, written in each other format; nothing is written. It names the member it clashes with (`clashing`) and the line that declares it, so the caller renames one of them to a name of its own (base_class_model.py, issue 306).

------
+ clashing

## MemberPathShared

A member edit named its member by a path more than one member of the class answers to, `_check_in` and `check_in` at `.../check-in`, since a path drops the leading underscore; nothing is written, since the edit would reach whichever of them the graph lists first. It names each member and the path that names it alone, its last part spelled as the code writes its name (`.../_check_in`, `.../check_in`) (base_class_model.py, issue 306).

## MemberNotDeclaredInCode

A member was renamed that the class's code names on its own object (`self.name`, `this.name`) but declares nowhere a read finds a member, such as a field an operation assigns after the object is built; nothing is written, since only the card would take the new name. It names the first line of the class's code that names it, so the caller declares the field where the object is built, or with a type hint in the class's body, and renames it again (base_class_model.py).

## ClassReferences

Where other code names a class or one of its members, which ooad-class.rename and ooad-class.rename_member write the new name on: each import of the class in every file that imports it with each use the import gives that name, and each place that reaches a member on an object of the class. A file that does not parse refuses the rename before any line is written; a line whose object's class the code does not tell is left and named in the answer, and so is each line of a second card of the class (class_references.py).

+ ClassReferences(node: Node, root: Path, persisted_on: Any, names_read: dict[Path, CodeNames] | None = None)
------
+ code_formats: list[str]
----
+ renamed(format: str, old: str, new: str, named: dict[Path, set[int]]): list[str]
+ callers_of(member: Node, name: str = ""): MemberCallers | None
+ callers_renamed(callers: MemberCallers | None, old: str, new: str): list[str]
+ lines_renamed(format: str, old: str, new: str, named: dict[Path, set[int]]): dict[Path, list[str]]
+ importing_files(): set[Path]
+ names_in(file: Path): CodeNames
+ files_declaring(name: str): list[str]
+ imports_called(old: str): dict[str, list[ClassReference]]
+ classes_extended(declared: Node): list[Node]
+ classes_extending(declared: Node): list[Node]
+ files_bringing_in(declared: Node): list[Path]
+ files_may_extend(declared: Node): list[Path]
+ own_object_naming(member: str): str
	// the first line of the class's code naming member on its own object, as file:line; empty when none does
+ files_using(*names: str): list[Path]

## NamesInPlace

A class's new name kept in place of its old one in each fact of the graph's nodes that names it, as a read of the lines a rename wrote now gives them, so a rename answers without the graph reading those files again: CardReferences keeps it on the cards it writes, and CodeNamesInPlace on the code (names_in_place.py).

## CodeNamesInPlace

The nodes of each code file a class's rename wrote, of every practice, holding the new name where a read of the file now gives it: each node a written line is in, its body and fingerprint as the file now writes them, the imports its folder keeps, the classes of the declaring file and the module's public classes. A class rename of Clean Engineering's graph finishes with it in place of reading those files again (names_in_place.py).

## KeptOfText

What a search of the code worked out from each file's text, kept from one edit to the next as long as the file holds that text.

## CardReferences

The lines of other classes' cards that name a class, which a rename of the class writes the new name on: a member typed by it, an operation that takes, answers or calls it, and a class that extends it. Which class of a name a card means is told by the graph's links, else by what the code imports, else by the document the class's own card is in; a line none of them tells is left and named in the answer (card_references.py).

## MemberCallers

Every place in code that calls or reads one member of a class, or gives a field its value by name, by file, and the lines that may and whose object's class the code does not tell, which a rename leaves and names in its answer (member_callers.py).

## MemberReads

The places of one code file that name a member, and whose member each names: the class's, another's, or not told by the code (member_reads.py).

## MemberOverrides

The members of one name that override one another, above and below the member renamed, which are renamed with it; a class whose base the code does not tell is named in the answer instead (member_overrides.py).

------
----
- _walked_read(): None
- _bases_read(declaring: Node, bases: list[str]): bool

## PackageImports

The imports of one Python file as they read once a package is moved, the file itself among what may move (python/package_imports.py).

## TypingNames

The names that type an object in a Python file: each parameter, field, local and function, followed to the values the file gives it (python/typing_names.py).

## CardHeadings

The headings of a project's markdown documents and the links that lead to them: which card a link names (card_headings.py). A link to a heading an edit gives other words is led to it by the markdown writer every edit is wrapped in (*HeadingLinks*, harness/graph/heading_links.py), not by Clean Engineering.

## CardCalls

The calls on every model document of a member, and of those that override it, on an object of the class that declares it, which a rename of the member writes its new name on (card_calls.py).

## MemberReach

The files that may name a member on an object of the class that declares it, or of one it is shared with, told by the names each file writes, so a rename reads no other file (member_reach.py).

## ParameterList

The parameters of one operation between their brackets in the code, written again with every parameter an edit leaves, and every comment, where a person put it (parameter_list.py).

## NamesLeft

The lines that still write the old name of a class or a member once it is renamed, which the rename names in its answer: found before the rename, while the code and the cards say what each name means (names_left.py).

## NameElsewhere

The files that write a renamed member's old name as text and name neither its class nor its module, such as one that asks for a fact or a tool by it, told together and kept short for a common word (names_left.py).

## TextOfCode

The lines of one code file told apart, where a place is code and where a string or a comment, read from the text alone, so a file the graph has not read can be searched (names_left.py).

## ImportsLeft

The lines that still take a class from the file it was declared in once it is moved to another, which the move names in its answer (names_left.py).

## FolderNode

What a module and a package share as folders of the project: the node tools that add a class or a package in it, rename it and move it, with everything in it and each import, link and setting that names it (folder_node.py).

## Package

A folder of code with no module card, in a module or in another package. No drawing shows it, and it is removed only once it holds no code but the file that opens it (package.py).

## ModuleMove

A module or a package moved or renamed with its whole folder: every change to the project's files is worked out before the first is written, the move is refused when one cannot follow, and a write that fails puts back what was moved (module_move.py).

## MovedCards

The text of each document once cards are taken to the end of the model document that describes their classes' new folder: each link to one of them, and each link it writes, leads where it led (moved_cards.py).

## CardsOfFolder

The cards that leave their model document as a folder moves: those of the classes its code declares, in a document outside the folder that describes it no more where it goes (moved_cards.py).

## MovedFolder

A folder that goes from one place in the project to another, and what each file says once it is there: its imports, its links, the dependencies a module card names and the settings that name the folder (moved_folder.py).

## ProjectTexts

The texts of a project's files as the graph's edits leave them, and those that name a folder (project_texts.py).

## ModuleDrawings

The drawings that show a module or the classes of its folder: what each drew before a move or a rename, kept with the change, and each drawn again after it, every cell a person placed where it was. An edit of a module's card, such as its seam, is drawn only in a modules drawing that shows the module, from the cards of every module that drawing shows (module_drawings.py).

## BoxesOnDrawing

The boxes of one drawing's text, each measured from the page's corner, by its cell's id; the draw.io diagram and the whiteboard each read and write them in their own way (module_boxes.py).

## ModuleBoxes

Where the box of each module stands on a modules drawing once one is moved or added: the moved box inside its new parent's, which grows to hold it, and every other box where a person placed it (module_boxes.py).

## NewModule

A module added to a module's folder by its card, which holds its purpose (module_card_files.py).

## ModuleRemoval

A module taken away: its card goes, and every other file of its folder stays, named in the answer. Refused while its folder holds code or another module, or another module's card depends on it (module_card_files.py).

## NewPackage

A package added to the folder of a module or a package by the one file that opens it, in the language of the nearest code (package_files.py).

## PackageRemoval

A package taken away: the file that opens it goes, and every other file of its folder stays, named in the answer. Refused while the folder holds other code or other code imports it (package_files.py).

## NewClass

A class added to the folder of a module or a package: declared in a file of the folder named for it, or in a code file given, and described on the model document nearest above the folder. Refused before anything is written when the folder has a class of that name or the file is no code file of it (new_class.py).

## HandedObjects

The objects a Python expression may answer one of: those it is handed when it calls a function that may hand one back (python/handed_objects.py).

## PythonLocals

The locals of a Python file that are given objects of more than one class, and each way of writing the file with one value in each place they are used, so the object a member is called on is told place by place (python/python_locals.py).

## CodeNames

Where one code file's code names a class or a member of an object, never in a comment, in the words of a string, or on another class the file calls by the same name (code_names.py). It reads a brace language; PythonNames reads Python from its syntax tree.

------
----
+ members_named(name: str): set[CodePlace]
+ passes_on(name: str, files: set[str]): bool
+ class_renamed(old: str, new: str, files: set[str], on_lines: Iterable[int] = ()): list[str]
+ names_as_code(name: str): bool

## CopiedObject

A copy of an object made with another value of a field, `replace(line, price=3)`: the object as the code writes it, and where the copy names the field, so a rename of the field reaches it (code_names.py).

------
+ object: str
+ place: CodePlace

## PythonNames : CodeNames

The names a Python file writes, read from its syntax tree as CodeNames reads a brace language's; a file that is not valid Python is refused as UnreadableSource (python/python_names.py).

## CodeScopes

The lines of a code file outside the classes and functions it declares, such as a spec's setups and observations, read scope by scope: a context of a spec reads what the setups around it make and nothing a context beside it does, so a member called there is told by the object it is called on (code_scopes.py).

+ CodeScopes(held: list[str], file: CodeFile, nodes: Iterable[Node])
------
----
+ holds(line: int): bool
+ around(line: int): ScopeRead
+ read_on(expression: str, name: str, line: int): list[Node]

## PythonLoads

The files of the project a Python file loads when it is imported: those its imports name outside a function and outside `if TYPE_CHECKING:`, and the `__init__.py` of each package they are in. A file an edit has not written yet is read as the edit will leave it, so a circular import is refused before any line is written (python/python_loads.py).

+ PythonLoads(root: Path, written: dict[str, list[str]] | None = None)
------
----
+ way(file: str, to: str): list[str]

## TypeImports

The imports an edit of a class's members needs in the code that declares the class, so the file loads whatever types they name: each type the project declares once is imported, one whose file loads this one is written as text, and one several files declare is refused as BaseNotImportable (type_imports.py).

------
----
+ read_by(block: list[str], target: TypeImports): ReadImports
+ told(before: list[str], after: list[str], logged: bool, given: ReadImports): tuple[list[str], ReadImports]
+ put_in(needed: ReadImports): bool

## ScriptTypeImports

The imports the types and decorators an edit of a class wrote need in the TypeScript file that declares it: each from the one project file that declares and exports it, else from the module another file imports it from. A name neither gives is answered with its line, for a person to import (script_type_imports.py).

------
----
+ needed_by(before: list[str], after: list[str]): list[str]
+ lines_unimported(names: list[str], place: Location): list[str]

## PythonTypes

The types the members of a Python class name, before an edit of it and after: the names its file has to import for them, which of those the file reads as it runs, and the lines with a type written as text where the file cannot import it as it loads (python/python_types.py).

+ PythonTypes(before: list[str], after: list[str], file_lines: list[str], file: str)
------
+ names_to_import: list[str]
+ names_run: set[str]
+ keeps_type_checks: bool
----
+ {static} bound_by(line: str): str
+ told(imported: set[str]): list[str]

## KeptCalls

The edges between a class's members and the code that calls them or that they call, held while an edit has the members read again from their file, so a later rename still finds every caller (class_references.py).

------
----
+ given_to(members: list[Node], renamed: dict[str, str]): None

## Concept : OoadNode

The part of a class's responsibility some of its members serve, named as the class's responsibility bullet names it, in title case with its short words small (`Placing the Order`): a `// Lines` line on a class card, a `concept: Lines` comment in a drawing, a board, JSON and code. It groups those members; they stay the class's own, with their nodes and the edges that reach them, so a step that invokes an operation reaches it whether or not it serves a concept. DDD's building blocks are classes, so an Entity or an Aggregate Root holds concepts the same way.

+ Concept(name: str, sequential_order: int = 0)
------
+ members: list[Property | Operation]
	// aggregation: the members that serve it, its class's properties then its operations, in the class's order
+ also_written_as: list[str]
	// each other spelling its file wrote its name in, differing only in case, which gather-members-by-concept reports
----
+ names(name: str): bool
	// whether name names it, whatever its case
+ written_as(name: str): None
	// its file wrote it as name here; another spelling joins also_written_as
+ group(member: Property | Operation): None
	// the member serves this concept from now on, and no other
+ clone(): Concept

## Property : InvariantHolder, OoadNode

+ Property(name: str, sequential_order: int = 0, type_hint: str = "")
------
+ type_hint: str
+ description: str
+ access: str
	// readable, writable, or both
+ stereotype: str
	// composition, aggregation, or association. Copied onto relationship.kind
+ cardinality: str
	// the // line. Copied onto relationship.cardinality
+ origin: str
	// the module the field comes from, written // from Billing
+ relationship: Relationship | None
	// set when the type names a domain class. A primitive or a third-party type such as string, Error, or Collection has none. Collection<Customer> relates to Customer
+ invariants: list[Invariant]
	// composition. Each // line under the field, in file order
+ callees: list[str]
	// a derived property can ask collaborators for its value, written under it as -> Sessions.saved
+ concept: Concept | None
	// the concept of its class it serves; none for the class's identity, written before the first concept
+ outside_groups: bool
	// whether a person wrote it after a concept's members while it serves none: it keeps that place, and gather-members-by-concept reports it
+ << composition >> arrow: FieldArrow
	// made once: the relationship arrow it stands for
----
+ take_note(text: str): None
	// a // line under the field: its stereotype, its cardinality, where it comes from, or an invariant
	-> FieldArrow.derive
+ notes(): list[str]
	// origin, cardinality, then invariants, in file order
+ save(): str
	// name: type
+ clone(): Property
+ as_record(): dict

## FieldArrow

The relationship arrow a property stands for (`property.py`), which the property makes once and keeps (`prop.arrow`).

+ FieldArrow(field: Property)
------
----
+ take(relationship: Relationship): None
	// becomes the arrow a relationship drawn to the field's type is: its kind, cardinality, and origin
	-> derive
+ take_kind(kind: str): None
	// an arrow of kind drawn to the field's type, unless a stronger kind already marks it
	-> derive
+ derive(): None
	// a relationship exists only when the type names a domain class; an unmarked lower-case collection adds none

## Operation : InvariantHolder, OoadNode

+ Operation(name: str, sequential_order: int = 0, return_type: str = "")
------
+ return_type: str
+ description: str
+ callees: list[str]
	// the -> lines under the operation: the collaborators it calls
+ body: CodeBody
	// the statements as read from code, in the language they were written in
	// empty when the operation came from markdown, JSON, or a diagram
+ invariants: list[Invariant]
	// composition. Each // line under the operation, in file order
+ parameters: list[Parameter]
	// composition
+ owner: str
	// the name of the class that holds this operation
+ concept: Concept | None
	// the concept of its class it serves; none when its class gathers its members under no concept
+ outside_groups: bool
	// whether a person wrote it after a concept's members while it serves none: it keeps that place, and gather-members-by-concept reports it
+ is_property: bool
	// a getter: the operation its class shows as a property, so its kind is `Property`
+ value_type: str
	// the type a reader gets back: its return type
+ is_static: bool
+ is_classmethod: bool
+ is_constructor_function: bool
	// a JavaScript constructor function: a capitalised `function` that assigns `this.` fields and its file calls with `new`; like a constructor, it reports no unrecorded state change
+ line: int | None
+ end_line: int | None
+ line_count: int | None
----
+ source_lines: tuple[int, int]
	// its line through its end line, else as many lines as its body counts
+ << composition >> source_facts: OperationSourceFacts
	// made once: its body, its fingerprint, the lines it spans, and the facts they give
+ take_parameters(parameters: list): None
	// each a `name: Type` line or a parameter to copy
+ declares_types: bool
	// the language it is written in has a syntax for a parameter's type; false for a JavaScriptOperation
+ save(): str
	// name(parameters): return type, with - for a private name
+ clone(): Operation
+ as_record(): dict

## InvariantHolder

What a property and an operation share: the // invariant lines under them.

------
+ invariants: list[Invariant]
+ description: str
	// the invariant lines joined, for formats that still read it
----
+ add_invariant(text: str): None
+ invariant_lines(): list[str]

## Invariant : OoadNode

A rule that must stay true for one property or one operation. The text is the // line. Order is the line order in the file.

+ Invariant(text: str, sequential_order: int = 0)
------
+ text: str

## MeasuredBody (Protocol)

An operation's body as the rules measure it, whichever way its parser read it (`practices/source_code/source_text.py`): as a span of text in any language (*SourceText*) or as a Python function's syntax tree (*PythonFunctionBody*). An operation keeps the same measures from either (`CodeOperation.measure_body`).
------
----
+ control_flow_depth(): int
+ unnamed_numbers(): list[str]
+ catches_everything(): bool
	// a catch that names no failure
+ swallows(): bool
	// a catch that drops what it caught: an empty one, or one that hands back a fallback value

## SourceText : MeasuredBody

A span of source in any language, an operation body or a class, and what the rules measure in its code. A markdown card's bullets are *CardBullets*' job.

+ SourceText(text: str)
------
----
+ control_flow_depth(): int
+ unnamed_numbers(): list[str]
+ catches_everything(): bool
	// `catch ()` or a bare `except:`; TypeScript's optional catch binding, `catch {`, is written on purpose and is not one
+ swallows(): bool
+ mixes_io_and_domain(): bool
+ calls_io_and_domain(): bool
+ mutates_without_record(): bool
+ has_prose_comment(hash_only: bool = False): bool
	// a `#` line, or a `//` comment outside every string literal, that narrates
+ prototype_swap(start_line: int): dict[str, str | int]
+ line_of(index: int): int
	// the line, counted from 1, holding the character at index
+ hits(pattern: Pattern): list[list]
	// [line, matched code] for each match
+ << composition >> brackets: BracketStructure
+ << composition >> failures: SpanFailures
	// made once: what the span raises
+ << composition >> collaborators: SpanCollaborators
	// made once: the objects the span builds and reads

## SpanFailures

The failures a span of source raises (`practices/source_code/source_text.py`), which its *SourceText* makes once and keeps (`span.failures`). What it catches the span answers itself, as every *MeasuredBody* does.

+ SpanFailures(span: SourceText)
------
----
+ raises_on_empty(): bool
	// a builtin failure raised on an empty value; a failure the program declares is a named refusal and is left out
+ exception_without_message(): str
+ generic_exception_message(): bool

## SpanCollaborators

The objects a brace-language span builds and reads (`operation_metrics.py`), which its *SourceText* makes once and keeps (`span.collaborators`).

+ SpanCollaborators(span: SourceText)
------
----
+ reaches_peer_private(own_objects: frozenset[str] = frozenset(), own_members: frozenset[str] = frozenset()): bool
	// a read of another object's `_` member; a member read off one of own_objects, or one its class declares (own_members), is its class's own
+ built(parameter_names: frozenset[str], start_line: int): list[tuple[str, int]]
	// the classes a constructor body builds with `new` that a caller cannot hand it, each with its line
+ locals_built_of(class_name: str): frozenset[str]
	// each local the body declares as a `new` object of the class

## BracketStructure

<<Value Object>> A span of brace-language source read for its brackets. Every reader of brace-language code asks it: the C-family parser, the type reader, the code bodies, Stories' code model, and *SourceText*.

+ BracketStructure(text: str)
------
----
+ closing_bracket(open_at: int, opener: str = "{", closer: str = "}"): int | None
+ opening_bracket(close_at: int, opener: str = "(", closer: str = ")"): int
+ top_level_indexes(mark: str): list[int]
+ top_level_index(mark: str): int
+ braced(open_at: int): str | None

## PythonFunctionBody : MeasuredBody

A Python function read from its syntax tree, and what the rules measure in it.

+ PythonFunctionBody(node: FunctionDef, owner: ClassDef | None)
	// a method keeps the class that declares it; a module function has none
------
+ << composition >> collaborators: FunctionCollaborators
	// made once: the objects the function builds and reads
----
+ control_flow_depth(): int
+ decorated(name: str): bool
	// by its bare name or read from its module: `@cached_property` and `@functools.cached_property` alike
+ parameters(): list[str]
+ callees(): list[str]
+ body(source: str): CodeBody
+ catches_everything(): bool
	// any `except` clause catches everything
	-> CatchClause.catches_everything
+ swallows(): bool
	// any `except` clause drops the failure it caught
	-> CatchClause.swallows
+ unnamed_numbers(): list[str]
+ packed_parameters(): dict[str, int]

## FunctionCollaborators

The objects a Python function builds and reads, read from its syntax tree (`operation_metrics.py`), which its *PythonFunctionBody* makes once and keeps (`function.collaborators`).

+ FunctionCollaborators(node: FunctionDef, owner: ClassDef | None)
------
+ << composition >> own: OwnObjects
	// made once from the node and its class: the names the function holds its own class's objects by, and the private members the class declares
----
+ reaches_peer_private(): bool
	// privacy in Python is per class: the class's own name, a parameter typed as it, the other operand of a comparison dunder, a local it builds from the class, and a loop over a field holding the class are all itself
+ built(): list[tuple[str, int]]
	// the classes a constructor builds that a caller cannot hand it, each with its line
	-> Constructions.collaborators

## Parameter : OoadNode

+ Parameter(name: str, sequential_order: int = 0, type_hint: str = "", default: str = "")
------
+ type_hint: str
+ operation_name: str
	// derived from the operation that holds it
+ property_setter: bool
	// the parameter is the one value a property setter takes; derived from the operation that holds it
+ in_typed_language: bool
	// the operation that holds it is written in a language with a syntax for a parameter's type; plain JavaScript has none
+ default: str
----
+ save(): str

## Relationship

Optional on a property. Cardinality lives here. A class reads these from its properties.

+ Relationship(target: str, kind: str = "", cardinality: str = "", description: str = "", sequential_order: int = 0)
------
+ target: str
+ kind: str
	// composition, aggregation, association, or relative
+ cardinality: str
+ description: str
+ sequential_order: int
----
+ translate_from(source: Relationship): None
+ clone(): Relationship
+ as_record(): dict

## ModuleContext

The module card, `.context/module-context.md`, of one code folder.

+ ModuleContext(folder: Path)
------
+ folder: Path
+ path: Path
----
+ exists(): bool
+ read(): str
	// empty when the folder has no card
	// the card's text is read once, the first time it is asked, and every question below is answered from it
+ has_modules_heading(): bool
+ names_seam(): bool
+ names_constraint(): bool
+ says_is_a_type_of(): bool
+ writes_child_parent_headings(): bool
+ model_blocks(): list[str]
	// model-fidelity detail written into the card: a ------ member list, a Sources / context list, a Live instance list
+ bullets(): ModuleMeta
	// the card's Purpose, Seam, and Dependencies bullets
+ folder_facts(): dict[str, object]
	// every fact above by the name a Module keeps it under, with whether the folder holds .context/bounded-context.md, and the seam terms and dependencies the card names (card_seam_terms, card_dependencies)

## ModuleMeta (module_context_files.py)

<<Value Object>> The Purpose, Seam, and Dependencies bullets of a modules-fidelity block, and the prose left beside them.

+ ModuleMeta(text: str)
------
+ purpose: str
+ seam_terms: list[str]
+ dependencies: list[str]
+ leftover: str
+ constraint: str
----
+ terms(raw: str): list[str]

## PublicSources

<<Value Object>> The documentation of a folder's public source files (`module_context_files.py`).

+ PublicSources(documentation: list[str])
------
----
+ count: int
+ internal_notes(): str
	// 'heading' for an internal-design section heading, 'mixed' for internal notes inline, else ''

## ScriptImports

<<Value Object>> The imports of one source file's text (`practices/source_code/script_imports.py`).

+ ScriptImports(source_text: str)
------
----
+ class_references(file: Path, root: Path): list[ClassReference]
	// each class it imports, re-exports, or reaches as module.Class, with the module it names it from
	-> PythonImports.references
	-> ScriptImportClauses.references
+ targets(file: Path, root: Path): list[str]
	// root-relative paths its relative script imports reach; a type-only import TypeScript erases is left out

## ClassReference

<<Value Object>> A class name a file names and the module it names it from (`practices/source_code/script_imports.py`), saved as `[source, name]`.
------
+ source: str
+ name: str
----
+ files(): list[str]
	// the files the module may be, from the source root

## ImportedClasses

Resolves each class reference to the one class definition it names, following re-exports (`imported_classes.py`).

+ ImportedClasses(classes: list[Node], references: dict[str, list[ClassReference]])
------
----
+ resolve(reference: ClassReference, importer: str): Node | None

## ModuleExposure

Records on each module what of its subtree leaves it: public class definitions by route, and its operations (`module_exposure.py`).

+ ModuleExposure(in_graph: PracticeNodes, classes: ProductionClasses, routes: PublicRoutes)
------
----
+ record(): None
	-> ClassNamers.by_class
	-> PublicRoutes.of
	-> operation_count

## PublicRoutes

The routes besides naming that make a class public: registered with a framework registry, or published as a toolset (`public_routes.py`).

+ PublicRoutes(registered: RegisteredClasses)
------
----
+ of(node: Node, operations: list[Node]): dict[str, str]

## ClassSourceFacts

What a class's source says (`source_facts.py`), which the class makes once and keeps (`oclass.source_facts`): the lines it spans, and the facts they give the rules, which it assigns to the class's declared fields, saved with the graph.

+ ClassSourceFacts(oclass: OoadClass)
------
+ span: SourceText
	// the lines it spans in its file, kept by take_lines
----
+ take_lines(lines: list[str]): None
	// keeps the lines from its line to its end line, and each operation's
	-> OperationSourceFacts.take_lines
+ load(): None
	// assigns the bold bullets its markdown card writes to the class's bold_interaction_lines and bold_invariant_lines
	-> CardBullets
+ held_fields(): dict[str, str]
	// its declared properties, then the fields the operations that build it assign
+ building_operations(): list[Operation]
	// its constructor, then each operation of the class the constructor calls on the object, and each they call in turn
+ constructor_fields(): list[Property]
	// a property for each public field the operations that build it assign that the class does not declare, at the line that assigns it, read from the lines of its file
+ assigned_fields(): list[Property]
	// the same fields read from the constructor's body, for a class carried into another language, which has no lines of a file of its own

## CodeClassSourceFacts : ClassSourceFacts

What the source of a class read from code says (`source_facts.py`): only a *CodeClass* makes one, so only a class read from code is measured. A class read from a markdown model document has none of these measures, not even empty ones.

+ CodeClassSourceFacts(oclass: CodeClass)
------
----
+ load(): None
	// what every class's lines give, then the measures of its code in the CodeClass's declared fields: method_count, operation_shapes, property_names, constructs, prose_comment, prototype_swap
	-> ClassSourceFacts.load
	-> SourceText.has_prose_comment
	-> SourceText.prototype_swap

## OperationShape

<<Value Object>> What a class read from code saves of each of its operations (`source_facts.py`, a TypedDict): a getter is a property node in the graph, so the class's own shapes are where a rule finds its getters among its operations.

------
+ name: str
+ is_property: bool
+ is_private: bool
+ callees: list[str]

## OperationSourceFacts

What an operation's source says (`source_facts.py`), which the operation makes once and keeps (`operation.source_facts`): its body and fingerprint, the lines it spans, and the facts they give the rules, which the operation keeps as its graph facts.

+ OperationSourceFacts(operation: Operation)
------
+ span: SourceText
	// the lines it spans in its file, kept by take_lines
----
+ take_body(text: str, language: CodeLanguage): None
	// the statements its parser read, as the operation's body; a body that is only what a render wrote from the model (notes, calls, the line that fails until it is written) is no body, and the operation keeps those calls, with their arguments, as its callees
	-> CodeLanguage.scaffold_calls
+ take_body_fingerprint(body: str): None
	-> BodyFingerprint.of_body
+ take_lines(lines: list[str]): None
+ load(): None
	// assigns to the operation's declared fields its span's fingerprint when its parser took none, I/O mixed with domain work, empty-case and message-less exceptions, unrecorded state changes, prose comments, and its card bullets
	-> SpanFailures
	-> BodyFingerprint.of_span
	-> CardBullets

## BodyFingerprint

<<Value Object>> The hash two operations share when their whitespace-collapsed text is the same (`source_facts.py`).

+ BodyFingerprint(text: str)
------
----
+ of_body(): str
	// none for a body too short for two copies of it to be a duplication
+ of_span(): str

## CardBullets

<<Value Object>> The bold Interaction and Invariant bullets of a span that is a markdown card (`operation_metrics.py`).

+ CardBullets(text: str)
------
+ interaction_lines: list[int]
+ invariant_lines: list[int]
	// by line, counted from 1; none of either for a span that is not markdown, and an Invariant bullet in a language section is left out

## DocComment

<<Value Object>> A class's doc comment as written: its `Module:` line, the stereotypes its first line marks, the intent the rest of it says, and the dependencies it lists last. It holds the text, reads what it says into a class, and is written from one.

------
+ stereotypes: list[str]
----
+ from_class(oclass: OoadClass, marked: bool): DocComment
	// the comment code writes for oclass: its module path line, its intent, marked with its stereotypes for a language with no decorators, then the dependencies that name details
+ describe(oclass: OoadClass): None
+ text(): str

## ClassHead

What sits above a class declaration in brace-language source: its doc comment and the stereotypes its decorators and comment lines carry. A decorator with no arguments is a stereotype; one with arguments configures the class.

------
+ doc: str
+ stereotypes: list[str]
----
+ above(text_before_class: str): ClassHead

## MarkdownCleanEngineeringModel : CleanEngineeringModel

The `markdown` format: a `#` heading per module and a `##` card per class, or a document of class cards under deeper headings.

------
+ module_type: type[MarkdownModule]
+ << composition >> cards: CardDocument | None
	// the card document it was read from, which writes it back as it was read; none for a plain model document
+ parse(text: str): MarkdownCleanEngineeringModel
	// fills this model and returns it; a card document keeps each card's text, so an unchanged class writes back as it was read
+ render(canonical: CleanEngineeringModel | None = None): str
	// a markdown model handed in writes itself; any other is translated in, then this model writes itself
	-> translate_from
	-> MarkdownModule.render

## MarkdownModule : Module

------
----
+ render(): str
	// heading, description, Purpose / Seam (terms) / Dependencies when the module shows no members, then each class card
+ render_cards(module_level: int, card_level: int): str

## ModuleCardLines

The lines of one module card, from its `#` heading, with each fact the card says written in the place the card keeps it, every other line as a person wrote it (markdown/module_card_lines.py). A module read from its card writes an edit through it.

------
----
+ write_language(text: str): None
+ write_seam(text: str): None
+ write_constraint(text: str): None

## ModuleFactNotWritable

Refuses an edit of a module its card cannot say: read again, the card would say something else, such as a seam term with a comma in it (markdown/module_card_lines.py).

## MarkdownOoadClass : OoadClass

------
+ members_above_divider: list[str]
	// the member lines its card writes above `------` that are not its constructor: no format reads them as members, and write-members-under-the-divider reports them
----
+ read_card(heading: ClassHeading, body: str, sequential_order: int): MarkdownOoadClass
	// class operation: the class a card shows, named and marked by its heading
	-> read_body
+ read_body(body: str): None
	// -> ClassCard(body).read_into(self): intent, constructor, properties, operations, and the dependencies it names
+ render(known_names: list[str] | None = None): str
	// its members written by ClassCard.lines_of
+ heading(known_names: list[str]): ClassHeading
	-> OoadClass.declared_bases
+ render_card(level: int): str
+ keep_card(card: str, heading: ClassHeading): None
	// remembers the card this class was read from

## ClassCard (markdown/class_card.py)

The one class-card notation Clean Engineering and DDD both read and write: the intent and constructor above `------`, the constructor only a signature named after the class, every other member line there kept on the class as `members_above_divider` to be reported, never read as a member, the properties between `------` and `----`, the operations below, each with the `->` calls and `//` notes under it, a private operation `- name()` read as `_name`, and the dependencies a card names. A card that writes no constructor line, as DDD's building blocks, starts at `------`.

+ ClassCard(body_lines: list[str], writes_constructor: bool = True)
------
+ description_length: int
----
+ read_into(oclass: OoadClass): None
+ lines_of(oclass: OoadClass, properties: list[Property] | None = None): list[str]
+ property_lines(properties): list[str]
+ operation_lines(oclass): list[str]
+ property_in(line): Property | None
+ operation_in(line): Operation | None

## ClassCardLines : HeadingNodeLines

The lines a class card is written on in a model document: its heading and the lines under it, as HeadingNodeLines takes them, whose description is the whole part of the card its read takes as the class's description (ClassCard.description_length), paragraphs and `- ` bullets with the lines under them. MarkdownOoadClass makes its heading lines with it (heading_lines_class), so ooad-class.edit_description writes over every line a read gives the description from.

------
----
+ described(description: str): None

## SketchFence (markdown/class_card.py)

A sketch's fence under a class heading, read onto the class: member lines in the class-card notation, `-> call` lines, owned members, sketch operations and properties, and `refs:` entries; it answers a *FenceRead* of the `invariant:` lines and the `repo:` repositories, which DDD's building blocks take.

+ SketchFence(lines: list[str])
------
----
+ read_into(oclass: OoadClass): FenceRead

## CardDocument

A model document of bold class cards under modules and resource groups, each one level deeper, as it was read: its lines in place, with each module where it stood.

+ CardDocument(model: MarkdownCleanEngineeringModel, card_level: int)
------
----
+ read(text: str, headings: list[tuple]): None
+ render(): str

## ClassHeading

A class heading as written: `Cart <<Aggregate Root>> : Basket, Auditable`, or a card's `**Cart** <<Entity>> — note`.

+ ClassHeading(name: str, stereotypes: list[str] = [], bases: list[str] = [], note: str = "")
------
+ name: str
+ stereotypes: list[str]
+ bases: list[str]
+ note: str
	// a card's note after its marks, kept as written
----
+ read(raw: str): ClassHeading
+ text(): str
+ card_text(): str

## JsonCleanEngineeringModel : CleanEngineeringModel

The `json` format: one array of module records.

------
----
+ parse(text: str): JsonCleanEngineeringModel
	// raises UnreadableSource when the text is not JSON or holds neither modules nor classes
	-> JsonModule.from_record
+ render(canonical: CleanEngineeringModel | None = None): str

## JsonModule : Module

------
----
+ from_record(record: dict, sequential_order: int): JsonModule
	-> JsonOoadClass.from_record
+ render(): str

## JsonOoadClass : OoadClass

------
----
+ from_record(record: dict, sequential_order: int): JsonOoadClass
	-> JsonProperty.from_record
	-> JsonOperation.from_record
	-> JsonRelationship.from_record
+ render(): str
+ load_property(source: Property): JsonProperty
+ load_operation(source: Operation): JsonOperation

## JsonProperty : Property

------
----
+ from_record(record: dict): JsonProperty

## JsonOperation : Operation

------
----
+ from_record(record: dict): JsonOperation

## JsonRelationship : Relationship

------
----
+ from_record(record: dict): JsonRelationship

## SketchCleanEngineeringModel : CleanEngineeringModel

The `sketch` format: the `clean engineering:` section of an integrated sketch, modules as `name/` headings and classes with their members beneath them.

------
----
+ parse(text: str): SketchCleanEngineeringModel
	-> SketchOutline.body_for
+ render(canonical: CleanEngineeringModel, previous: str | None = None): str
	// the clean engineering: section; in previous, it replaces the section already there

## CodeSpelling

How a language writes the receiver, a constructor call, and the end of a statement.

+ CodeSpelling(receiver: str, construct: str, statement_end: str, camel_case: bool, base_call: tuple)
------
+ receiver: str
+ construct: str
+ statement_end: str
+ camel_case: bool
+ base_constructor: str
+ base_receiver: str
+ list_of: str
+ generic_brackets: tuple[str, str]
+ import_statement: str
+ import_pattern: str
	// how it writes and reads an import of names from a module
+ dotted_modules: bool
	// whether it names a module with dots (Python) rather than as a path

## CodeLanguage

How one programming language spells what every code format writes the same way. Python, TypeScript, JavaScript, and Java are instances, not subtypes: they differ only in data. Stories and BDD code formats use the same instances.

+ CodeLanguage(name: str, line_comment: str, indent: str, unfinished: str, spelling: CodeSpelling, type_names: dict[str, str], suffixes: tuple[str, ...] = ())
	// one instance per language, held as the module constants PYTHON, TYPESCRIPT, JAVASCRIPT, and JAVA
------
+ name: str
+ suffixes: tuple[str, ...]
+ line_comment: str
+ indent: str
+ unfinished: str
	// the statement that fails loudly when a body is not written. Never a silent no-op
----
+ comment(text: str): str
+ is_unfinished(text: str): bool
	// the body is empty, a placeholder (... or pass), or this language's unfinished statement
+ identifier(name: str): str
	// snake case for python, camel case otherwise
+ type_name(hint: str): str
	// the language's name for a Python type hint such as str or list
+ assignment(name: str): str
	// the constructor line that stores a parameter on the new object
+ interaction(callee: str): str
	// one -> collaborator.operation note as a call in this language. Empty for a prose note
+ scaffold_calls(text: str): list[str] | None
	// the calls a body holds when it is only what interaction and the notes wrote above the unfinished statement; None for any other body
+ base_constructor_arguments(text: str): list[str] | None
	// what a body in this language passes to its base class's constructor; None when it calls none
+ base_constructor_call(arguments: list[str]): str
+ imports_in(text: str): list[tuple[str, list[str]]]
	// each import of names the text states, its module as a path
+ import_line(module: str, names: list[str]): str
	// one import as this language writes it; a render into another language writes the imports the source's preamble states

## CodeBody

The statements inside one operation, test, or step, kept with the language they were read in. The one rule every code format uses to write a body lives here.

+ CodeBody(text: str = "", language: CodeLanguage | None = None)
	// text is dedented. A body that is_unfinished in its language is empty
------
+ text: str
+ language: CodeLanguage | None
+ is_empty: bool
----
+ mentions(word: str): bool
+ lines_in(language: CodeLanguage, indent: str, unfinished: str): list[str]
	// same language: the text as read, under indent
	// another language: the text commented out under a note naming its language, then unfinished
	// empty: unfinished
	// unfinished is the line that marks a body still to write: language.unfinished for production code, the BDD signature marker for a spec, the step placeholder for a story
	// an empty unfinished writes no line: a constructor whose assignments complete it
+ in_language_of(other: CodeBody, language: CodeLanguage): CodeBody
	// whichever of self and other is written in language, self first. Neither: self
	// render uses this to keep a body from the previous file when the model's body is not in the target language

## WrittenBlock

The source lines around one block of code that no node holds, kept exactly as read: a BDD describe, context, or it; a story, scenario, or step chain. The language writes these lines back unchanged while the node still has the key it was read with.

+ WrittenBlock(language: CodeLanguage, key: str | tuple | None, heading: list[str])
------
+ language: CodeLanguage
+ key: str | tuple | None
+ lead: list[str]
+ heading: list[str]
+ inside: list[str]
+ inline: str
+ closing: list[str]
+ close: list[str]
+ << composition >> lead_body: CodeBody
	// made once when the reader sets lead
+ << composition >> closing_body: CodeBody
	// made once when the reader sets closing
+ << composition >> inside_body: CodeBody
	// made once when the reader sets inside or inline
----
+ is_in(language: CodeLanguage, key: str | tuple | None): bool
+ inside_for(body: CodeBody): list[str] | None
	// the lines exactly as read while the model's body still says the same

## InsideLines

The lines inside one block of a file, from the line after its heading up to its closing line, which its child blocks divide.

+ InsideLines(lines: list[str], inside: tuple[int, int])
------
+ lines: list[str]
+ start: int
+ end: int
----
+ split(children: list[tuple[int, int]]): tuple
	// the lines inside the block as setup, the lines above each child, and the lines after the last child

## CallGraphEntry

One line of an indented call graph, written with the same `->` and `<-` arrows as a model operation's interactions. Only *CallGraph* makes one; Stories and BDD realizations add lines through it.

------
+ depth: int
+ kind: str
	// call, out, or in
+ text: str

## CallGraph : list[CallGraphEntry]

An indented call graph: the operations a step or an observation reaches.

------
----
+ read(text: str): CallGraph
	// adds the lines of a fenced or plain call-graph block, each at the depth its indent gives
+ add_line(line: str, depth: int): None
	// an arrow line keeps its direction; any other line is a call
+ block(): str
+ callees(): list[str]

## CodeCleanEngineeringModel : CleanEngineeringModel

A class model written as code. The walk and the body rule live here; each language's module, class, property, and operation spell their own lines.

------
+ language: CodeLanguage
+ module_type: type[CodeModule]
	// the language's module, whose class_type, operation_type, and property_type are the language's parts
+ suffixes: tuple[str, ...]
	// the source file extensions it reads
----
+ file_module(): Module
	// the module the last parsed text forms, kept with that text even when it holds no class
+ render(canonical: CleanEngineeringModel, previous: str | None = None): str
	Invariant: an operation body read in this language is written back exactly as read
	// becomes the canonical model once, as the language's parts, then writes itself; a model from another language also declares each field its constructors assign (declare_assigned_fields), takes the imports its preamble states in this language's spelling, extends its bases by this language's names for them (type_name), and a constructor calls its base class's constructor with what the source passed, assigning only the rest
	-> translate_from
	-> render_class
+ operation_body(class_name: str, operation_name: str): CodeBody
	// the body this model read. "constructor" finds the constructor in any language
+ render_class(oclass: CodeClass, known_names: list[str], kept: CodeCleanEngineeringModel): list[str]
	// the class's stand-in lines, else its opening, properties with their notes, constructor, operations, closing
	-> CodeClass.opening
	-> CodeProperty.lines
	-> CodeOperation.signature
+ render_body(operation: Operation, previous: CodeBody): list[str]
	// a body read in another language is translated statement by statement; a statement outside the subset stays in its own language under a note naming it, and the body then ends with the unfinished statement
	-> CodeBody.in_language_of
	-> BodyTranslation.translate
	-> CodeBody.lines_in
+ file_header(preamble: CodeBody): list[str]

## CodeModule : Module

------
+ class_type: type[CodeClass]

## CodeClass : OoadClass

A class as one language writes it. Only a class read from code is one, so only it declares the measures of its code; its source facts fill them when they load.

------
+ language: CodeLanguage
+ method_count: int
+ operation_shapes: list[OperationShape]
+ property_names: list[str]
+ constructs: list[str]
	// the classes its constructor builds that its caller cannot hand it
+ prose_comment: bool
+ prototype_swap: dict[str, str | int]
	// the code that swaps an object's class and its line; empty when it swaps none
+ total_complexity: int
+ classes_depended_on: int
+ unshared_method_groups: int
	// the three measures the reader keeps of a file a read names, each kept only once a tool has supplied it
+ << composition >> source_facts: CodeClassSourceFacts
+ property_type: type[CodeProperty]
+ operation_type: type[CodeOperation]
+ is_contract: bool
+ inherited_accessors: tuple[CodeOperation, ...]
----
+ constructor(): CodeOperation | None
+ stand_in_lines(): list[str] | None
	// lines written instead of the class; JavaScript writes an example type as a note
+ opening(known_names: list[str]): list[str]
	// a blank line, the doc comment, the stereotype decorators, then the declaration for its kind
- _doc, _doc_intent, _stereotype_decorators, _interface_declaration, _class_declaration, _heritage, _class_modifiers
	// the pieces of opening each language spells for itself; only opening asks them
+ closing(has_members: bool): list[str]
+ block_close(): list[str]
+ constructor_lines(constructor: Operation | None, body: list[str]): list[str]
+ constructor_parameters(constructor: Optional[Operation]): List[tuple[str, str, str]]
	// the constructor's own parameters, else the class properties
+ declaration_lines(texts: FileTexts, place: Location | None): ClassDeclarationLines
+ declared_beside(name: str, description: str, adapter: type): List[str]
+ writes_properties_as_getters(): bool
+ needs_import(lines: List[str], name: str): bool
+ imports_put_in(lines: List[str], modules: dict[str, str]): List[str]
+ import_module_of(file: str): str
+ file_imports(lines: list[str], module: str): PythonImports | None
+ field_behind(name: str): str
+ accessors(): list[CodeOperation]
+ decorator_names(stereotypes: List[str]): List[str]

## FieldBehindPropertyUnknown : ValueError

A constructor added for a parameter a read-only property names, whose getter answers no one field of the object, such as one joining two fields: nothing is written, since the constructor would set a field nothing reads. It names the class and the property, so the constructor's body is written by hand.

## ClassDeclarationLines : NodeLines

The lines a class is declared on in its code file, as its language spans them, which a class added just after it is put in after (card 5f6847ca70a3).

------
----
+ put_after(lines: List[str]): int

## CodeProperty : Property
------
----
+ note_lines(): list[str]
+ lines(contract: bool): list[str]

## CodeOperation : Operation

------
+ paths_through: int
+ readability_score: int
	// the two measures a tool supplies of a file a read names, each kept only once the tool has supplied it; its lines and parameters are facts every read keeps
----
+ take_brace_body(text: str, callees: list[str]): None
	// a brace-language parser gives it the statements inside its braces, which it keeps as its body
+ load_brace_body_facts(): None
	// what the rules measure on its brace-language body, once its class holds it: the measures of its body, then reads of another object's private members (an object of its own class, by the class's name, a parameter typed as it, or a `new` of it, and a member its class declares, are its own)
	-> measure_body
	-> SpanCollaborators.reaches_peer_private
+ measure_body(body: MeasuredBody): None
	// control-flow depth, a catch that catches everything, a catch that swallows, and unnamed numbers, from the body its parser read as text or as a syntax tree
+ doc_text(): str
	// the description when it is the operation's own text, not one joined from its comments
+ signature(contract: bool): list[str]
+ is_constructor_of(oclass: OoadClass): bool
+ answers_to(oclass: OoadClass, operation_name: str): bool

## BraceCleanEngineeringModel : CFamilyParse, CodeCleanEngineeringModel

A class model written in a brace language: TypeScript, JavaScript, or Java. Each reads its own text through the brace-language reading it shares.

## CFamilyParse

The brace-language reading mixed into BraceCleanEngineeringModel: reads TypeScript, JavaScript, or Java source into the model's own one module of classes, with each operation's body kept in the model's language.

------
+ language: CodeLanguage
	// the language of the model it is mixed into
----
+ parse(text: str): CFamilyParse
	// fills the model's modules with the language's own parts and returns the model
	// the preamble, each class with its doc comment, stereotypes, and the bases its heritage clause names, each field with its line, then the top-level functions
	// a TypeScript constructor parameter with an access modifier (`private readonly page: BoardPage`) is a field as well
	// a capitalised top-level function that assigns `this.` fields and the file calls with `new` is a constructor function
	// every operation records its line and its end line
	-> ClassHead.above
	-> ModuleSourceFacts.take_lines

## PythonCleanEngineeringModel : CodeCleanEngineeringModel

The `python` format.

------
+ language: CodeLanguage
	// PYTHON (the source_code constant)
----
+ parse(text: str): PythonCleanEngineeringModel
	// read from the syntax tree; text that does not parse raises UnreadableSource
+ file_header(preamble: CodeBody): list[str]

## PythonModule : CodeModule

Keeps the syntax tree its file was read into.

------
+ tree: ast.Module | None
----
+ keep_tree(tree: ast.Module): None
	// also records the module's private functions only one class calls
	// every import and from-import, absolute or relative, read from the kept tree

## PythonClass : CodeClass, PythonProperty : CodeProperty, PythonOperation : CodeOperation

Python spelling. The stereotypes are decorators with no arguments: @aggregate_root.
------
----
+ needs_import(lines: List[str], name: str): bool
+ PythonOperation.from_function(node: FunctionDef, text: str, owner: ClassDef | None): PythonOperation
	// the whole operation from its own syntax tree: signature, body as written, and what the rules measure
	-> PythonFunctionBody
+ imports_put_in(lines: List[str], modules: dict[str, str]): List[str]
+ import_module_of(file: str): str
+ file_imports(lines: list[str], module: str): PythonImports | None
+ PythonProperty.from_annotation(node: AnnAssign, order: int): PythonProperty

## TypeScriptCleanEngineeringModel : BraceCleanEngineeringModel

The `typescript` format.

------
+ language: CodeLanguage
	// TYPESCRIPT (the source_code constant)
----
	// its parts, TypeScriptClass, TypeScriptProperty, TypeScriptOperation, spell TypeScript (the installer's adapter writer calls its method writer *AdapterMethod*, so the name is this model's alone).
	// The stereotypes are decorators with no arguments: @AggregateRoot()

## TypeScriptImports

The imports of one TypeScript file: what gives it a name, how it exports one, and where one more import goes, quoted and ended as its others are (typescript/typescript_imports.py).

------
----
+ gives(name: str): bool
+ exports(name: str): str
+ with_statements(statements: list[str]): list[str]

## JavaScriptCleanEngineeringModel : BraceCleanEngineeringModel

The `javascript` format.

------
+ language: CodeLanguage
	// JAVASCRIPT (the source_code constant)
----
	// its parts, JavaScriptClass, JavaScriptProperty, JavaScriptOperation, spell JavaScript. An example extension class
	// becomes a comment pointing at its base type. JavaScript has no interfaces, so an interface is a class that says it
	// is one, and the bases past the one it extends are named in an // implements line

## JavaCleanEngineeringModel : BraceCleanEngineeringModel

The `java` format.

------
+ language: CodeLanguage
	// JAVA (the source_code constant)
----
	// its parts, JavaClass, JavaProperty, JavaOperation, spell Java

## DiagramNode

One placed cell. Draw.io writes it as HTML; the box, its placement, and its arrows are shared.

------
+ geometry: Box
+ cell_id: str
+ parent_id: str
+ group: str
	// the module the node belongs to; card placement keeps one group's cards together
----
+ height(): int

## DiagramClass : OoadClass, DiagramNode

A class on a page. The format fills the label.

------
----
+ height(): int
	// grows with the number of properties and operations

## ImportedClass : DiagramClass

A compact card for a class owned by another module, drawn beside the local class it links.

------
+ from_module: str
----
+ key_properties(): list[Property]
	// the first four properties
+ height(): int

## DiagramModule : Module, DiagramNode

A module on a page: purpose, seam, nesting, and height. The format fills the label.

------
+ nested: bool
+ seam_bullets: int
	// how many seam terms the card lists before it ends the list with `...`; six unless a subclass says otherwise
----
+ height(): int
+ header_height(): int
+ purpose_line(): str
+ shown_seam_terms(): list[str]

## ContainmentForest

Path nesting and dependency depth for ordering modules on a page.

------
+ by_name: dict[str, Module]
+ children_of: dict[str, list[str]]
+ roots: list[str]
----
+ build(modules: list[Module], synthesize_parents: bool = False): ContainmentForest
+ module_dep_depth(name: str): int

## DiagramCleanEngineeringModel : CleanEngineeringModel

The diagram format draw.io extends. A modules view (`is_modules_view`: modules with no class members to show) stops at modules; a class view continues through properties and operations.

## Box (harness/whiteboard)

The one rectangle a laid-out card, a draw.io cell, and a whiteboard element are placed in; the layout uses the
framework's own.

+ Box(x: float, y: float, w: float, h: float)
------
+ center: tuple[float, float]
----
+ holds(other: Box): bool
+ overlaps(other: Box): bool
+ shifted(rightward: float, downward: float): Box
+ moved_to(left: float, top: float): Box
+ clear_gap_to(other: Box): float

## DiagramArrow

The line drawn between two cards for every relationship one class has to another. Several properties can stand behind one arrow, so it carries their names as its label.

+ DiagramArrow(source: str, target: str, kind: str = "association", label: str = "")
------
+ source: str
+ target: str
+ kind: str
+ label: str
+ exit_side: str
+ entry_side: str
+ exit_point: tuple
+ entry_point: tuple
+ corners: list[tuple]
+ routed: bool
+ path: list[tuple]
	// exit point, corners, entry point

## CardPlacement

Finds the grid position for every card that leaves the fewest crossings and the shortest arrows.

+ CardPlacement(cards: list[DiagramNode], arrows: list[DiagramArrow])
	Invariant: a base sits above what derives from it, and an owner above what it owns
	Invariant: the search is seeded, so the same model always gives the same diagram
------
----
+ place(): None
	// swaps cards on a compact grid, keeping each swap that scores better
	-> DiagramNode.geometry

## ArrowRouter

Routes every arrow between the placed cards.

+ ArrowRouter(cards: list[DiagramNode], arrows: list[DiagramArrow], obstacles: list[Box] = (), kept_paths: list[list] = ())
	Invariant: an arrow never passes through a card or runs along another arrow, and each has its own end points
	Invariant: the inheritance arrows of two or more subclasses that reach one base from the same side join into one trunk — a drop from each subclass to a shared bar, and one line from the bar to one point on the base; a single subclass keeps a direct arrow
------
----
+ route(): list[DiagramArrow]
	// lays each inheritance trunk first, breaking it into separate arrows when its lines would cross a card or run along another arrow
	// then routes the other arrows shortest first, and lifts each that crosses another and searches again with the rest in place
	-> DiagramArrow.corners

## CodeMeasure

<<Value Object>> One measure of code (`measures/code_measures.py`): the name its fact is kept under and a project's config chooses a tool for, what a table calls it in plain English with the tool's own name for it in brackets, how a sentence says a value of it, and whether it is a measure of a function, a class or a module.

------
+ name: str
+ label: str
+ phrase: str
+ of: str
+ existing: str
	// the fact the reader already keeps that gives the measure, such as `line_count`; empty for a measure kept under its own name
+ counted: bool
+ not_taken_fact: str
	// the fact a node keeps in place of the measure when no tool could take it, holding why
----
+ value_on(node: Node): float | int | None
	// the measure as node holds it; none when no fact on node gives it
+ said_of(value: float | int): str
	// `14 paths through it (cyclomatic complexity)`

## ChosenTools

The tool a project chose for each measure in each language, and the limit of each measure (`measures/code_measures.py`): the shipped table, which fills in Python and TypeScript, with the project's own `code_measures` laid over it.

+ ChosenTools(chosen: Mapping | None, config: Path | None)
	Invariant: a project whose config has no `code_measures` section chose no tools, and none of its code is measured
------
+ measures_code: bool
+ config: Path
----
+ of_project(folder: Path): ChosenTools
	// the choices of the `.context/config.json` of folder, a project's top folder
	-> ContextConfig.load
+ tool_name(measure: CodeMeasure, language: str): str | None
	// none for a measure the project wrote `not measured` for; raises NoToolChosen when nobody chose
+ limit(measure: CodeMeasure): float | None
	// none for a measure kept for information only, and for every measure of a project with no `code_measures` section

## MeasuringTool

One tool behind one question (`measures/measuring_tools.py`): this measure, of this node. *LizardTool* takes a function's paths and readability score, a class's total complexity, and the lines of code of a module's longest file; *RadonTool* takes the maintainability index of a module's least maintainable Python file; *ReaderTool* counts from the graph's nodes and edges what no fact keeps yet (the classes a class depends on, the methods one call into it can set off, the modules that import a module, the average total complexity of a module's classes, and a module's copied blocks through *CopiedBlocks*), and the groups of a Python class's methods that share no data (*MethodGroups*). No tool repeats a fact the reader already keeps.

------
+ name: str
----
+ value(measure: CodeMeasure, measured: MeasuredNode): float | int | None
	// raises ToolDoesNotTakeMeasure for a measure it was wrongly chosen for, and MeasuringToolNotInstalled when the outside tool is missing

## MeasuredNode

<<Value Object>> One node a measure is taken of (`measures/measuring_tools.py`): the node, the reading that holds it, and the checked files it was read from.

------
+ node: Node
+ reading: GraphReading
+ files: tuple[Path, ...]
+ file: Path
+ lines: tuple[int, int]

## CheckedCodeMeasures

The code measures the reader keeps of the files a read names, such as the files a validate checks (`measures/checked_measures.py`).

+ CheckedCodeMeasures(reading: GraphReading, files: list[Path], chosen: ChosenTools, tools: dict[str, type[MeasuringTool]])
	Invariant: test code is not measured
------
----
+ take(): None
	// keeps each measure of each function, class and module read from the named files on its node; a measure no tool could take is kept as the reason, on the first node of the file it was asked of
	-> ChosenTools.tool_name
	-> MeasuringTool.value

## CodeMeasureLimit : ProductionCodeRule

One measure held to its limit on the nodes that carry it (`rules/code_measure_limits.py`): `limit-paths-through-a-function`, `keep-functions-readable`, `limit-function-lines`, `limit-class-complexity`, `limit-class-methods`, `keep-class-methods-sharing-data`, `limit-class-coupling`, `limit-class-response`; and on a module (*ModuleMeasureLimit*), `limit-module-file-lines`, `keep-module-files-maintainable`, `limit-average-class-complexity`, `limit-modules-importing`, `limit-copied-code-blocks`.

------
+ measure: CodeMeasure
+ advice: str
----
+ check_production(node: Node, context: RuleCheckContext): list[Finding]
	// nothing for a node no read measured; the reason, for a node that keeps why its measure could not be taken; else the node when its measure is over the project's limit
	-> ChosenTools.limit
