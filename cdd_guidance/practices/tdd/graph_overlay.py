"""What TDD gives the knowledge graph: the tier each test file is in, the real resources a unit test reaches and the
boundaries it stubs, recorded as facts on the node each file gives (a BDD spec, and a Stories story read from its
acceptance test file); and, on the code those tests drive, whether a test reaches each public operation and names each
declared exception. Its rules then read one fact on one node."""
from __future__ import annotations

import re
from pathlib import Path

from cdd_guidance.practices.bdd.bdd import Bdd
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.clean_engineering.model import MODULE_FUNCTION_HOLDER
from cdd_guidance.practices.clean_engineering.reading.code_file import CodeSpan
from cdd_guidance.practices.clean_engineering.reading.compared_reads import FactReads
from cdd_guidance.practices.clean_engineering.reading.kept_reads import KeptReads, text_digest
from cdd_guidance.practices.source_code.code_reach import CodeReach, KeptCodeFiles
from cdd_guidance.practices.source_code.test_files import ProjectTestCode
from cdd_guidance.practices.stories.model.story_map import HEADED_IN_FACT
from cdd_guidance.practices.stories.stories import Stories
from cdd_guidance.practices.tdd.tiers import TEST_CODE_SUFFIXES, is_code_file, real_resources_in, stubs_in, tier_of
from harness.graph.graph import READ_AT_FIDELITY, Graph, Node
from harness.graph.kept_scans import KeptScans
from harness.graph.load_scope import LoadScope
from harness.graph.rule_reach import ChangeSoFar
from harness.graph.pattern_overlays import GraphOverlay
from harness.graph.skipped_folders import scanned_files

# The tiers whose examples run a boundary for real.
_REAL_TIERS = ("heavy", "e2e")
# What each test file's text imports and stubs, kept by the text: every refresh records them for each story and spec
# the graph holds, and a file that holds many stories, or did not change, is searched once.
_KEPT_REAL_RESOURCES = KeptReads(real_resources_in)
_KEPT_STUBS = KeptReads(stubs_in)


def _capitalised_words(text: str) -> frozenset[str]:
    return frozenset(_CAPITALISED_WORD.findall(text))


# The capitalised words each test file's text writes, kept by the text: the code under test is worked out again after a
# refresh that changed it, and searched every test file again each time (card 2f5349326f11).
_KEPT_CAPITALISED_WORDS = KeptReads(_capitalised_words)
# A body that does nothing: only a pass, an ellipsis, or a raise of NotImplementedError. An operation with such a body,
# or with none, as in a model document, is not written yet, so no test is asked of it.
_EMPTY_BODY = re.compile(r"^(?:pass|\.\.\.|raise NotImplementedError(?:\(.*\))?)?$", re.DOTALL)
# The bases every exception class reaches, by the ending of their names.
_EXCEPTION_ENDINGS = ("Error", "Exception", "Warning")
# What TypeScript and JavaScript name a class's constructor, which making the class runs, as Python's __init__.
_SCRIPT_CONSTRUCTOR = "constructor"
_CAPITALISED_WORD = re.compile(r"\b[A-Z]\w+")
# The node types a test file's code calls or reads.
_CALLED_TYPES = ("Operation", "Property")
# What a member declares of the class a call chained after it is looked up on.
_TYPE_FACTS = ("return_type", "value_type", "type_hint")
# Each word a test file's text writes, kept by the text: a test file whose words name nothing Clean Engineering holds
# reaches none of it, so it is not walked (``TestFileCalls._names_held``).
_WORD = re.compile(r"[A-Za-z_$][\w$]*")
_KEPT_WORDS = KeptReads(lambda text: frozenset(_WORD.findall(text)))
# What the code under test writes on Clean Engineering's nodes, and the facts of them it reads, so a refresh that changed
# none of those keeps what it wrote on each node read again (``TddOverlay._code_unchanged``).
_CODE_UNDER_TEST_READS = FactReads(
    ("reached_by_a_test", "named_by_a_test"), facts=frozenset({"body_text", "is_private", "is_property", "is_setter", "bases", READ_AT_FIDELITY})
)
_BODY_TEXT = "body_text"
# What each test file's code calls, kept on Clean Engineering's root so the graph's saved file keeps it (*TestFileCalls*).
_TEST_FILE_CALLS = "test_file_calls"
# What an editor may put first in a file, which Clean Engineering's parse leaves out of the text it parses.
_BYTE_ORDER_MARK = "\ufeff"


class TddOverlay(GraphOverlay):
    """TDD's part of the graph: it adds no nodes, only facts on the test files of the practices it supplements and on
    the code they test."""

    # The practice and node type each test file is read into.
    TEST_FILE_NODES = ((Bdd, "Spec"), (Stories, "Story"))
    writes_facts = frozenset(
        {"tier", "real_resources", "stubbed_boundaries", "subject", "heavy_examples", _TEST_FILE_CALLS, *_CODE_UNDER_TEST_READS.writes}
    )

    def __init__(self, pattern) -> None:
        super().__init__(pattern)
        # What each test file's code calls, kept from one read of the graph to the refreshes after it.
        self._test_file_calls = TestFileCalls()
        # The files of test code under the graph's folder, from the paths a scan listed (*KeptScans*), kept with that
        # scan and the test code they were told apart by while the scan stays as it was.
        self._test_code_files: tuple[tuple[Path, ...], ProjectTestCode, list[str]] | None = None

    def let_go_of(self, graph: Graph) -> None:
        """Forget what each test file called and which files are test code, kept from graph's reads, once graph is let
        go of: the supplement lives on with the session's practices, and the members the walks kept held the whole
        graph a session let go of (card e7b35642083b). The next graph takes the walks back from its saved file."""
        if self._test_file_calls.kept_from(graph):
            self._test_file_calls = TestFileCalls()
            self._test_code_files = None

    def candidate_files(self, root: Path) -> list[Path]:
        """Every file under root in a language test code is written in: the overlay reads each file of test code for the
        resources it imports and the boundaries it stubs, a spec a graph holds no BDD for among them."""
        return scanned_files(Path(root).resolve(), set(TEST_CODE_SUFFIXES))

    def read(self, graph: Graph) -> None:
        if not graph.folder:
            return
        root = Path(graph.folder)
        texts = TestFileTexts(KeptCodeFiles.of(graph), root)
        named = self._named_files(graph)
        holds_tests = False
        for practice_class, node_type in self.TEST_FILE_NODES:
            practice = graph.practices.loaded(practice_class)
            if practice is None or practice.reading.in_graph is None:
                continue
            for node in practice.reading.in_graph.nodes(node_type):
                files = self._test_files_of(node)
                holds_tests = holds_tests or bool(files)
                if files and self._is_to_record(node, files, named):
                    self._record(node, files, texts)
        if holds_tests:
            HeavyExamples(graph).record()
        clean = graph.practices.loaded(CleanEngineering)
        if clean is None or clean.reading.in_graph is None:
            return
        self._read_test_code(graph, clean, texts)
        if not texts:
            return
        change = self._code_unchanged(graph, clean)
        if change is not None and self._test_file_calls.kept_through(clean.reading, texts.read, self._named_files(graph)) and self._reaches_as_before(graph, clean, change):
            _CODE_UNDER_TEST_READS.carry(change.pairs)
            return
        CodeUnderTest(graph, clean, texts.read, self._test_file_calls).record()

    def _named_files(self, graph: Graph) -> set[str] | None:
        """Each file the read under way names, from the graph's folder; none on a read of the whole working copy, which
        names none."""
        named = graph.scope.named
        if named is None:
            return None
        root = Path(graph.folder)
        return {path.relative_to(root).as_posix() for path in named if path.is_relative_to(root)}

    def _code_unchanged(self, graph: Graph, clean: CleanEngineering) -> ChangeSoFar | None:
        """What the refresh under way changed in Clean Engineering, when it changed nothing the code under test reads
        but what each test file calls and what the project's ways reach, which the overlay asks of each after: of the
        files the refresh names, those Clean Engineering reads are code files read again (``code_files_read_again``),
        whose nodes are each read again under the identity of one it replaces, no node coming or going, no edge
        joining other nodes, and no fact the code under test reads changing, a body set to other text that is written
        still or empty still left in, and none at all when one of them is test or example code, whose bodies name the
        classes a test names; or the refresh read none of Clean Engineering's nodes again, as a story map edited by hand
        changes only facts of its File node. None otherwise, and on a whole read: a comment added to one file worked out
        what every test reaches again, over every operation of the repository, and a story map described by hand did, 2 s
        (card 2f5349326f11). A step reworded in a scenarios file reads its story tests again unchanged with it, which
        worked out every test's reach again, 1 s (card 3f1a7a65122c)."""
        change = graph.build.change_so_far(clean)
        if change is None or change.types or change.joined_kinds is None or change.joined_kinds:
            return None
        changed = change.facts & _CODE_UNDER_TEST_READS.facts
        if changed - {_BODY_TEXT} or (changed and not self._bodies_written_alike(change.pairs)):
            return None
        if not change.pairs and not change.dropped_files:
            # Clean Engineering read nothing again, as when a document it holds alone changed, such as a story map.
            return change
        reading = clean.reading
        held = reading.code_files_read_again(change)
        if held is None:
            return None
        test_code = reading.test_code
        if changed and any(test_code.is_test_code(file) or test_code.is_example_code(file) for file in held):
            return None
        return change

    def _reaches_as_before(self, graph: Graph, clean: CleanEngineering, change: ChangeSoFar) -> bool:
        """Whether the project's ways reach what they reached when the code under test was last worked out: always when
        the refresh read none of Clean Engineering's nodes again, though nothing was worked out yet since the graph was
        opened from its saved file, whose facts hold what was; else when what they reached moves to the nodes read again
        (``CodeReach.carries``). The first story map edited by hand after a restart worked out every test's reach again,
        2 s (card 2f5349326f11)."""
        if not change.pairs and not change.dropped_files:
            return True
        return CodeReach.of(graph).carries(clean.reading.in_graph)

    def _bodies_written_alike(self, pairs: list[tuple[Node, Node]]) -> bool:
        """Whether each node read again with another body is written still, or empty still, as its predecessor was: the
        only thing the code under test reads of a body of production code."""
        return all(self._body_empty(before) == self._body_empty(now) for before, now in pairs if before.get_fact(_BODY_TEXT) != now.get_fact(_BODY_TEXT))

    def _body_empty(self, operation: Node) -> bool:
        return bool(_EMPTY_BODY.match(str(operation.get_fact(_BODY_TEXT) or "").strip()))

    def _read_test_code(self, graph: Graph, clean: CleanEngineering, texts: TestFileTexts) -> None:
        """Add the text of each file of test code Clean Engineering's reading names under the graph's folder, which a
        graph that holds no BDD, such as a validate of the code, reads as no spec: without them every exception only a
        spec names would read as named by no test. A refresh of named files in a graph of the whole working copy reads
        every file of test code, as the whole read did: what a test reaches is worked out again over all the code, so a
        test left out would leave the operations only it reaches unreached."""
        for relative in self._test_code_under(graph, clean):
            if relative not in texts:
                texts.add(relative)

    def _test_code_under(self, graph: Graph, clean: CleanEngineering) -> list[str]:
        """Each file of test code under the graph's folder, from it: on a read of the whole working copy, or a refresh of
        named files in it, each a scan of its folders lists, worked out again only when that scan changed; on a load of
        named files alone, each of those."""
        root = Path(graph.folder)
        test_code = clean.reading.test_code
        scope = graph.scope
        if not scope.over_whole:
            return self._test_code_in(scope.source_files(root, set(TEST_CODE_SUFFIXES)), root, test_code)
        kept = KeptScans.of(graph)
        scans = tuple(file for folder in LoadScope(scope.folder, under=scope.under).roots(root) for file in kept.files(scope, folder, set(TEST_CODE_SUFFIXES)))
        last = self._test_code_files
        if last is not None and last[1] is test_code and last[0] == scans:
            return last[2]
        found = self._test_code_in(sorted(set(scans)), root, test_code)
        self._test_code_files = (scans, test_code, found)
        return found

    def _test_code_in(self, paths: list[Path], root: Path, test_code: ProjectTestCode) -> list[str]:
        relatives = (path.relative_to(root).as_posix() if path.is_absolute() else path.as_posix() for path in paths)
        return [relative for relative in relatives if test_code.is_test_code(relative)]

    def _test_files_of(self, node: Node) -> list[str]:
        """The files of test code node is written in: its own file when it stands in one, as a spec or a story read
        from its test does; else each file in code its story is headed in (``headed_in``), as a story on the story map
        stands on the map's line while its tests are code."""
        own = node.source.file if node.source is not None else ""
        if is_code_file(own or ""):
            return [own]
        return list(dict.fromkeys(file for file, _line in node.get_fact(HEADED_IN_FACT, None) or [] if is_code_file(file)))

    def _is_to_record(self, node: Node, files: list[str], named: set[str] | None) -> bool:
        """Whether node's tier, resources and stand-ins are recorded by this read: on a read of the whole working copy
        (named none), and else when the read made node, which holds no tier yet, or named one of its test files, whose
        text may have changed. A node kept keeps what was recorded of it: recording every spec and story again took
        each refresh through 1,579 of them on this repository, whatever file changed (card bdf717056bba)."""
        return named is None or node.get_fact("tier") is None or not named.isdisjoint(files)

    def _record(self, node: Node, files: list[str], texts: TestFileTexts) -> None:
        """The tier node's first file is in, and what the unit tests among files show: the real resources each imports,
        by its file and line, and the boundaries they stub. Each file's text is read once, however many stories it
        holds."""
        for file in files:
            texts.add(file, missing="")
        read = texts.read
        unit = [file for file in files if tier_of(file) == "unit"]
        node.set_fact("tier", tier_of(files[0]))
        node.set_fact("real_resources", [[file, line, module] for file in unit for line, module in _KEPT_REAL_RESOURCES(read[file])])
        node.set_fact("stubbed_boundaries", [stub for file in unit for stub in _KEPT_STUBS(read[file])])


class TestFileTexts:
    """The text of each test file one read of the overlay looks at, by its path from the graph's folder, taken from the
    code files kept for the graph (*KeptCodeFiles*): a refresh of one file read every test file of the repository again
    whatever file changed (#187), where now a test file is read again only when its text changed since."""

    def __init__(self, kept: KeptCodeFiles, root: Path) -> None:
        self._kept = kept
        # The graph's folder, which each test file is named from.
        self._root = root
        # Each test file's text, by its path from the graph's folder.
        self.read: dict[str, str] = {}

    def __contains__(self, file: str) -> bool:
        return file in self.read

    def __bool__(self) -> bool:
        return bool(self.read)

    def add(self, file: str, missing: str | None = None) -> None:
        """Take the text of the test file at file, unless it is taken already; a file that is not there is taken as
        missing, or left out when missing is none."""
        if file in self.read:
            return
        kept = self._kept.file(self._root / file)
        if kept is not None:
            self.read[file] = kept.text
        elif missing is not None:
            self.read[file] = missing


class HeavyExamples:
    """Which of a unit spec's examples a heavy or e2e spec runs for real: an example is the same when it has the same
    should sentence under the same subject, the spec's outermost describe. Each spec keeps its subject and how many of
    its examples have one (``heavy_examples``), so the rule on a spec that stubs a boundary reads one fact."""

    def __init__(self, graph: Graph) -> None:
        self._graph = graph
        bdd = graph.practices.loaded(Bdd)
        self._bdd = bdd.reading.in_graph if bdd is not None else None

    def record(self) -> None:
        if self._bdd is None or not self._is_touched():
            return
        examples = self._examples_by_file()
        tiers = {spec.source.file: spec.get_fact("tier") for spec in self._bdd.nodes("Spec")}
        real = {example for file, found in examples.items() if tiers.get(file) in _REAL_TIERS for example in found}
        for spec in self._bdd.nodes("Spec"):
            own = examples.get(spec.source.file, {})
            spec.set_fact("subject", next(iter(own.values()), ""))
            spec.set_fact("heavy_examples", len(set(own) & real))
        # What this wrote is no change for the next read to look at.
        self._is_touched()

    def _is_touched(self) -> bool:
        """Whether a node BDD holds was touched since this was last asked (*NodesTouched*), as one that came, went or
        moved under another is: with none touched, every spec keeps the subject and the examples it was given, so a
        refresh of other code walks none of BDD's nodes (card 2f5349326f11)."""
        touched = self._bdd.touched.take(type(self).__name__)
        return touched is None or bool(touched)

    def _examples_by_file(self) -> dict[str, dict[tuple[str, str], str]]:
        """Each spec file's examples, as (subject, sentence) in lower case, each with its subject as written."""
        found: dict[str, dict[tuple[str, str], str]] = {}
        subjects: dict[int, str] = {}
        for observation in self._bdd.nodes("Observation"):
            subject = self._subject_of(observation, subjects)
            if subject:
                found.setdefault(observation.source.file, {})[(subject.casefold(), observation.name.strip().casefold())] = subject
        return found

    def _subject_of(self, observation: Node, subjects: dict[int, str]) -> str:
        """The outermost describe an observation sits under; empty for one under none. Each describe's subject is kept
        in subjects, by the describe's id, so the observations under one describe walk up to it once between them, where
        each walking up to its spec took a third of the overlay's read in a one-file refresh (card 2f5349326f11)."""
        above: list[Node] = []
        node = self._graph.edges.direct_parent(observation)
        while node is not None and node.type != "Spec" and id(node) not in subjects:
            above.append(node)
            node = self._graph.edges.direct_parent(node)
        subject = subjects.get(id(node), "") if node is not None else ""
        for described in reversed(above):
            if not subject and described.type == "Description":
                subject = described.name.strip()
            subjects[id(described)] = subject
        return subject


class CodeUnderTest:
    """What the tests the graph read reach in the code Clean Engineering read. A test reaches an operation when an
    observation or a step invokes it, when test code invokes it (a helper a spec calls), when one of the ways the
    project names in its config reaches it (*CodeReach*: a publishing decorator, a registry, an entry point), or when an
    operation a test reaches invokes it. A test names an exception when the class's name is written in a test file or in test code.
    Each public operation that has a body keeps whether a test reaches it (``reached_by_a_test``), and each public
    exception class whether a test names it (``named_by_a_test``); a graph that read no test records neither."""

    def __init__(self, graph: Graph, clean: CleanEngineering, texts: dict[str, str], test_file_calls: TestFileCalls) -> None:
        self._graph = graph
        self._clean_reading = clean.reading
        self._clean = clean.reading.in_graph
        self._test_code = clean.reading.test_code
        self._texts = texts
        self._test_file_calls = test_file_calls

    def record(self) -> None:
        operations = self._clean.nodes("Operation")
        reached = self._reached(operations)
        for operation in operations:
            if self._is_asked_a_test(operation):
                operation.set_fact("reached_by_a_test", id(operation) in reached)
        named = self._names_in_tests(operations)
        for declared in self._clean.nodes("OoadClass"):
            if self._is_production_code(declared) and not declared.name.startswith("_") and self._is_exception(declared, set()):
                declared.set_fact("named_by_a_test", declared.name in named)

    def _reached(self, operations: list[Node]) -> set[int]:
        """Every member a test reaches: those an observation or step invokes, those in test code, those a test file's
        own code calls, such as an example's body or its setup starting the app a heavy spec sends requests to, and
        those the project's ways reach, then every member one of them invokes, followed through Clean Engineering's own
        invokes links."""
        edges = self._clean.edge_index
        reached = {id(edge.parent): edge.parent for edge in edges.of("invokedBy")}
        reached.update((id(operation), operation) for operation in operations if self._test_code.is_example_code(operation.source.file))
        reached.update((id(member), member) for member in self._called_by_test_files())
        ways_reach = CodeReach.of(self._graph).reached_in(self._clean)
        reached.update((id(operation), operation) for operation in operations if id(operation) in ways_reach)
        waiting = list(reached.values())
        while waiting:
            for edge in edges.from_parent("invokes", waiting.pop()):
                if id(edge.child) not in reached:
                    reached[id(edge.child)] = edge.child
                    waiting.append(edge.child)
        return set(reached)

    def _called_by_test_files(self) -> list[Node]:
        """The members each test file's code calls, as Clean Engineering joins a file's calls through what it imports:
        the calls a spec makes in its examples and setups, which are written in no operation of its own."""
        return self._test_file_calls.called(self._clean_reading, self._texts)

    def _is_asked_a_test(self, operation: Node) -> bool:
        """A public operation of production code that has a body: not a private one, a constructor or another
        double-underscore member, a property, or an operation whose body is not written yet."""
        if operation.name.startswith("_") or operation.name == _SCRIPT_CONSTRUCTOR or operation.get_fact("is_private") or operation.get_fact("is_property") or operation.get_fact("is_setter"):
            return False
        # The rule is one of the code fidelity, so an operation its reading recorded at another fidelity is left out; one
        # no reading recorded a fidelity for is judged by its own body.
        if operation.fidelity_read_at not in ("", "code"):
            return False
        return self._is_production_code(operation) and not _EMPTY_BODY.match(str(operation.get_fact("body_text") or "").strip())

    def _is_production_code(self, node: Node) -> bool:
        file = node.source.file or ""
        return is_code_file(file) and not self._test_code.is_example_code(file)

    def _names_in_tests(self, operations: list[Node]) -> set[str]:
        """Each capitalised word a test file or an operation of test code writes: the class names tests can name."""
        words: set[str] = set()
        for text in self._texts.values():
            words.update(_KEPT_CAPITALISED_WORDS(text))
        for operation in operations:
            if self._test_code.is_example_code(operation.source.file):
                words.update(_KEPT_CAPITALISED_WORDS(str(operation.get_fact("body_text") or "")))
        return words

    def _is_exception(self, declared: Node, seen: set[int]) -> bool:
        """Whether a class is an exception: one of its bases, or a base of a base the graph holds, is named as one."""
        if id(declared) in seen:
            return False
        seen.add(id(declared))
        if any(str(base).rsplit(".", 1)[-1].endswith(_EXCEPTION_ENDINGS) for base in declared.get_fact("bases") or []):
            return True
        return any(self._is_exception(edge.child, seen) for edge in self._graph.edges.from_parent("baseClass", declared))


class WalkedTestFile:
    """One test file's code as it was last walked: its text, the members it called then, and those it looked up on a class
    and reached none by (``looked_up_unreached``). One taken back from a saved graph knows its text only by its digest,
    and holds the text once it is asked about the same."""

    def __init__(self, text: str | None, digest: str, members: list[Node], unreached: list[str]) -> None:
        self._text = text
        self.digest = digest
        self.members = members
        self.unreached = unreached
        # What the saved graph keeps of the walk: the digest, the members' node ids, and the lookups that reached none.
        self.record = [digest, [member.node_id for member in members], unreached]

    @classmethod
    def from_walk(cls, text: str, members: list[Node], unreached: list[str]) -> WalkedTestFile:
        return cls(text, text_digest(text).hex(), members, unreached)

    @classmethod
    def from_record(cls, record: list, in_graph) -> WalkedTestFile | None:
        """The walk record keeps, its members found among the nodes in_graph holds; none when one of them is gone, so
        the file is walked again."""
        digest, node_ids, unreached = record
        members = [in_graph.node(node_id) for node_id in node_ids]
        if any(member is None for member in members):
            return None
        return cls(None, digest, members, list(unreached))

    def moved(self, moved: dict[int, Node]) -> WalkedTestFile:
        """This walk with each member read again in its place moved to the node that replaces it, of the same identity."""
        if not any(id(member) in moved for member in self.members):
            return self
        walked = WalkedTestFile(self._text, self.digest, [moved.get(id(member), member) for member in self.members], self.unreached)
        walked.record = self.record
        return walked

    def found_again(self, in_graph, held: set[int]) -> WalkedTestFile:
        """This walk with each member no longer held, by its id among held, moved to the node of its identity in_graph
        read in its place, of the same type and the same declared type (``_TYPE_FACTS``). A refresh reads every node of a
        changed file again, and a test calls a member by its identity, which a body written again does not change; one
        gone, of another type or declaring another return or value type, is left, and the file is walked again, since a
        call chained after it is looked up on the class it now returns. This is the one rule by which a walk follows
        the nodes a refresh read again. A check of graph.py
        walked every test file calling a Graph member again after a change elsewhere in it, 8 to 21 s (card
        6d6f0b9bd93e)."""
        moved: dict[int, Node] = {}
        for member in self.members:
            if id(member) in held:
                continue
            now = in_graph.node(member.node_id)
            if now is not None and id(now) in held and now.type == member.type and all(now.get_fact(fact) == member.get_fact(fact) for fact in _TYPE_FACTS):
                moved[id(member)] = now
        return self.moved(moved) if moved else self

    def is_of(self, text: str) -> bool:
        """Whether the file was walked as text."""
        if self._text is None and text_digest(text).hex() == self.digest:
            self._text = text
        return self._text == text


class OperationLines:
    """The lines of each file of test or example code its operations are written on, while the file holds the text
    Clean Engineering parsed them from (``parsed_digest``). A test file's walk reads only its code outside them: Clean
    Engineering's read walked each operation's code to link its calls, and the code under test follows each operation of
    test or example code through those links (``CodeUnderTest._reached``), so walking it again with the whole file took
    18% of the walk of harness/graph's 177 test files (card ff16edb05e9a). Any other file a test reads, such as a helper
    a story test names, is walked whole, since the code under test follows no operation of it (card 5e9b8174d969); and
    so is a file whose text is no longer the one Clean Engineering parsed, as one edited on disk that it has not read
    again, since the links of its operations are of the old text and its lines may hold other code now: told by the
    digest Clean Engineering keeps of each file it parses, through refreshes with no rules and the graph's save, where a
    digest the walk took when it first ran took a text edited after the parse as the one parsed (card ffdd3688b48f)."""

    def __init__(self, clean_reading) -> None:
        self._reading = clean_reading

    def code_outside(self, file: str, text: str) -> str:
        """The code of file, whose text is text, with each line an operation the graph holds of file is written on left
        empty, so every other line stays the line it was: in test or example code whose text is the one Clean
        Engineering parsed; else its code whole."""
        code = CodeSpan.code_of(text)
        reading = self._reading
        if not reading.test_code.is_example_code(file) or reading.parsed_digest(file) != text_digest(text.removeprefix(_BYTE_ORDER_MARK)).hex():
            return code
        left_out = {
            number for node in reading.in_graph.naming_lines_of(file)
            if node.type == "Operation" and node.source.file == file and node.source.start_line and node.source.end_line
            for number in range(node.source.start_line, node.source.end_line + 1)
        }
        return "".join(("\n" if line.endswith("\n") else "") if number in left_out else line for number, line in enumerate(code.splitlines(keepends=True), start=1))


class TestFileCalls:
    """The members each test file's code calls, kept from one read of a graph to the refreshes after it, and with the
    graph's saved file on Clean Engineering's root (``test_file_calls``): walking the code of every test file again on
    each refresh, or on the first refresh after a start, took most of a minute on a large repository, whatever file
    changed. A refresh walks a test file again only when what it calls may have changed: its text changed, Clean
    Engineering's read links the file again, the file names a class or a module function the read changed, or it called,
    or looked up and missed, a member of a changed name on a class related to one declaring it (*ChangedDeclarations*),
    or a member it called is gone from the graph; a member a refresh read again, whatever its body, is the same member (``WalkedTestFile.found_again``). A whole read of the code walks every file again."""

    def __init__(self) -> None:
        self._in_graph: object | None = None
        self._relinked: object | None = None
        # Each test file's walk, by the file's path.
        self._calls: dict[str, WalkedTestFile] = {}
        # Each test file weighed beside those walks whose words named none of the graph's classes and module functions,
        # so it was not walked (``kept_through``).
        self._naming_none: set[str] = set()

    def called(self, clean_reading, texts: dict[str, str]) -> list[Node]:
        """The members the code of each test file in texts calls, by its path, walked again only when it may call others
        now."""
        relinked = self._reads_since(clean_reading)
        self._seen(clean_reading)
        in_graph = clean_reading.in_graph
        held = {id(member) for kind in _CALLED_TYPES for member in in_graph.nodes(kind)}
        named = self._names_held(clean_reading)
        operations = OperationLines(clean_reading)
        walked: dict[str, WalkedTestFile] = {}
        naming_none: set[str] = set()
        for file, text in texts.items():
            if not is_code_file(file):
                continue
            kept = self._calls.get(file)
            if kept is None and _KEPT_WORDS(text).isdisjoint(named):
                naming_none.add(file)
                continue
            if kept is not None:
                kept = kept.found_again(in_graph, held)
            if kept is None or self._may_call_others(file, text, kept, relinked, held):
                reach = clean_reading.code_index.file(file).reach_of(CodeSpan(operations.code_outside(file, text)))
                members = list(dict.fromkeys(reach.members))
                kept = WalkedTestFile.from_walk(text, members, reach.looked_up_unreached(members))
            walked[file] = kept
        self._calls, self._naming_none = walked, naming_none
        self._kept_with_graph(in_graph)
        return [member for walk in walked.values() for member in walk.members]

    def kept_from(self, graph: Graph) -> bool:
        """Whether the walks kept are of graph's Clean Engineering nodes."""
        return getattr(self._in_graph, "graph", None) is graph

    def kept_through(self, clean_reading, texts: dict[str, str], named_files: set[str] | None) -> bool:
        """Whether every test file in texts calls what it called when last walked, through a refresh that read nodes
        again in place of those of the same identity: each member a file called moves to the node read again in its place
        (``WalkedTestFile.found_again``, as in ``called``), and no file need be walked again (``_may_call_others``). A
        file not walked before, or one that may call others now, answers no; ``called`` walks it. It is asked only of a
        refresh that changed no name (``TddOverlay._code_unchanged``), so a file weighed beside the walks kept that named
        none of the graph's classes and module functions names none still unless the refresh read it again: it is
        weighed by its words again only when it is among named_files, those the refresh names (none on a whole read),
        and the names held are worked out only for the files weighed. Working them out on every refresh, to weigh every test file that names no class,
        took 0.27 s of the overlay's 0.43 s on this repository (card bdf717056bba)."""
        relinked = self._reads_since(clean_reading)
        in_graph = clean_reading.in_graph
        held = {id(member) for kind in _CALLED_TYPES for member in in_graph.nodes(kind)}
        self._calls = {file: walk.found_again(in_graph, held) for file, walk in self._calls.items()}
        named: set[str] | None = None
        for file, text in texts.items():
            if not is_code_file(file):
                continue
            kept = self._calls.get(file)
            if kept is None:
                if named_files is not None and file not in named_files and file in self._naming_none:
                    continue
                named = self._names_held(clean_reading) if named is None else named
                if _KEPT_WORDS(text).isdisjoint(named):
                    self._naming_none.add(file)
                    continue
                return False
            if self._may_call_others(file, text, kept, relinked, held):
                return False
        self._seen(clean_reading)
        return True

    def _reads_since(self, clean_reading) -> list:
        """Each read of Clean Engineering since the files were last walked (*RelinkedFiles* ``since``), the oldest first:
        a refresh that ran no rules, as a restart or a view makes, read beside no walk, and the refresh with the rules
        after it may read the same file as it was. Forget every file walked when one of them read the whole graph, or
        too many were made to keep; on a graph not seen before, take back the walks its saved file kept, unless it was
        read whole since it was opened."""
        relinked = clean_reading.relinked_files
        fresh = clean_reading.in_graph is not self._in_graph
        reads = [] if relinked is None else relinked.since(None if fresh else self._relinked)
        if fresh or reads is None:
            self._naming_none = set()
        if fresh:
            self._in_graph = clean_reading.in_graph
            self._calls = {} if reads is None else self._taken_back(clean_reading.in_graph)
        elif reads is None:
            self._calls = {}
        return reads or []

    def _names_held(self, clean_reading) -> set[str]:
        """Each word a test file's code reaches Clean Engineering's nodes of production code by: the name of each class
        and module function it holds, and the module and the folder of each file they are written in, which an import
        names. Test and example code is left out, since what it reaches is followed from its own members whether a test
        file is walked or not (``CodeUnderTest._reached``). A test file whose words name none of them reaches nothing
        under test, so it is not walked until it does: a graph
        read by names holds the code of the files opened since, 18 classes of this repository's, and walking every one
        of its 1,207 test files on the first refresh with the rules took 16 s of an after-edit check and 10 s of a story
        map's drawing (cards 602dc28cef6c, 8171655e763e)."""
        named: set[str] = set()
        test_code = clean_reading.test_code
        for kind in ("OoadClass", "Operation"):
            for node in clean_reading.in_graph.nodes(kind):
                if test_code.is_test_code(node.source.file) or test_code.is_example_code(node.source.file):
                    continue
                if kind == "OoadClass" or node.get_fact("owner") == MODULE_FUNCTION_HOLDER:
                    named.add(node.name)
                path = Path(node.source.file or "")
                named.update((path.stem, path.parent.name))
        named.discard("")
        return named

    def _seen(self, clean_reading) -> None:
        """Note Clean Engineering's last read as weighed."""
        self._relinked = clean_reading.relinked_files

    def _taken_back(self, in_graph) -> dict[str, WalkedTestFile]:
        """The walks the graph's saved file kept on Clean Engineering's root, each whose members it still holds."""
        saved = in_graph.root.facts.get(_TEST_FILE_CALLS) or {}
        taken = {file: WalkedTestFile.from_record(record, in_graph) for file, record in saved.items()}
        return {file: walk for file, walk in taken.items() if walk is not None}

    def _kept_with_graph(self, in_graph) -> None:
        """Keep each file's walk on Clean Engineering's root, so the graph's saved file keeps them; set again only when
        one changed, so a refresh that walked nothing again changes no fact."""
        records = {file: walk.record for file, walk in self._calls.items()}
        if records != in_graph.root.facts.get(_TEST_FILE_CALLS):
            in_graph.root.set_fact(_TEST_FILE_CALLS, records)

    def _may_call_others(self, file: str, text: str, kept: WalkedTestFile, reads: list, held: set[int]) -> bool:
        """Whether the test file at file may call other members than it did when it was walked: its text changed, a
        member it called is gone, or one of Clean Engineering's reads since (reads, none when it read nothing since the
        last walk) links it again or changed what its code reaches by."""
        if not kept.is_of(text) or any(id(member) not in held for member in kept.members):
            return True
        return any(self._read_reaches(read, file, text, kept) for read in reads)

    def _read_reaches(self, read, file: str, text: str, kept: WalkedTestFile) -> bool:
        """Whether one read of Clean Engineering links the test file at file again for more than reading its text, which
        is as it was walked, again (``links_past_its_read``), or changed what its code reaches by."""
        declared = read.declarations
        if declared is None:
            return False
        return read.links_past_its_read(file) or declared.are_named_in(file, text) or declared.changes_reach(kept.unreached, kept.members)
