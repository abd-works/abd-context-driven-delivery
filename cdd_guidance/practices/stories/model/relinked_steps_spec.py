"""The steps and examples a refresh links again: only those it read again, those that lost an edge to a node it dropped,
those whose code names what Clean Engineering read again or dropped, and those whose domain-term links lead to a model
document it read again. A refresh of one code file in the Bookshop project links a handful of steps, not all 70, and
leaves the graph a whole read of the same files leaves: the same nodes, edges, and rule results."""

import re
import shutil
import sys
from pathlib import Path, PurePath

from expects import be_above, be_below, equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices a graph holds
from cdd_guidance.practices.stories.model.fixtures.bookshop_project import PRACTICES, BookshopWorkingCopy
from cdd_guidance.practices.stories.model.graph_reading import StoryLinks, story_file_of
from cdd_guidance.practices.stories.model.modelled_areas import ExampleObservations
from cdd_guidance.practices.stories.model.relinked_steps import RelinkedSteps
from cdd_guidance.practices.stories.model.story_tree import StoryTree
from cdd_guidance.practices.stories.model.term_links import ModelHeadings, TermLinks
from harness.graph.graph import Graph
from harness.graph.spec_support import graph_state, state_differences
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_ORDER = "src/bookshop/order.py"
_PARCEL = "src/bookshop/parcel.py"
_ORDER_PAID = "ordering/order/order_paid.py"
_DOMAIN_MODEL = ".context/domain-model.md"
_SUBMIT_ORDER = "story_tests/check-out/place-order/submit-order/submit_order_story.test.py"
_PACK_ORDER = "story_tests/fulfil-order/pack-order/pack_order_story.test.py"
_CHANGE_QUANTITY = "story_tests/fill-cart/add-books/change_cart_line_quantity_story.test.md"
_SEARCH_SHARED = "story_tests/browse-books/search-books/search-books.story.shared.py"
# A shared story file of Browse Books, written as Fulfil Order's is: each step function named _.
_SEARCH_SHARED_TEXT = '''"""Browse Books: the shared scenarios the Python tiers replay."""

from __future__ import annotations

from story_tests.shared_stories import SharedStories

shared_stories = SharedStories("Browse Books")


@shared_stories.scenario("Search Books", "Search by a word of the title")
def _(s):
    @s.when("the Customer searches for Tales")
    def _(world):
        world.found = ["Tiny Tales"]

    @s.then("the Bookshop shows Tiny Tales")
    def _(world):
        assert world.found == ["Tiny Tales"]
'''


class _CountedSteps:
    """The steps the links from Stories to the code and to the model documents link, counted while the count runs."""

    def __init__(self) -> None:
        self.code: list[str] = []
        self.terms: list[str] = []
        self._code_link = StoryLinks._link_step
        self._term_link = TermLinks._link_step

    def start(self) -> None:
        code, terms, code_link, term_link = self.code, self.terms, self._code_link, self._term_link

        def counting_code(links, step):
            code.append(step.node_id)
            return code_link(links, step)

        def counting_terms(links, step):
            terms.append(step.node_id)
            return term_link(links, step)

        StoryLinks._link_step = counting_code
        TermLinks._link_step = counting_terms

    def stop(self) -> None:
        StoryLinks._link_step = self._code_link
        TermLinks._link_step = self._term_link


def _edited(project: BookshopWorkingCopy, file: str, old: str, new: str) -> _CountedSteps:
    """Replace old with new in file of project, refresh the graph with that file, and answer the steps the refresh
    linked."""
    path = project.root / file
    text = path.read_text(encoding="utf-8")
    assert old in text, f"{file} no longer holds {old!r}"
    path.write_text(text.replace(old, new), encoding="utf-8")
    counted = _CountedSteps()
    counted.start()
    try:
        project.graph.refresh([file])
    finally:
        counted.stop()
    return counted


class _FoldersAsked:
    """How many times a refresh's choice of the steps to link again (*RelinkedSteps*) asks the folders of the domain model,
    the document the steps' term links lead to, while it is counted."""

    def __init__(self, project: BookshopWorkingCopy) -> None:
        self.asked = 0
        self._document = (project.root / _DOMAIN_MODEL).resolve()
        self._kept = PurePath.parents

    def __enter__(self) -> "_FoldersAsked":
        counted, kept = self, self._kept

        def counting(path):
            if path == counted._document and sys._getframe(1).f_code.co_filename.endswith("relinked_steps.py"):
                counted.asked += 1
            return kept.fget(path)

        PurePath.parents = property(counting)
        return self

    def __exit__(self, *_failure) -> None:
        PurePath.parents = self._kept


class _CodeBefore:
    """Each step whose code before it the links from Stories to the code put together, while it is counted."""

    def __init__(self) -> None:
        self.steps: list[str] = []
        self._kept = StoryLinks._code_before

    def __enter__(self) -> list[str]:
        steps, kept = self.steps, self._kept

        def counting(links, step):
            steps.append(step.node_id)
            return kept(links, step)

        StoryLinks._code_before = counting
        return steps

    def __exit__(self, *_exc) -> None:
        StoryLinks._code_before = self._kept


class _ReachedNow:
    """The file of each step whose calls the links from Stories to the code work out from its code while it holds."""

    def __init__(self) -> None:
        self.files: list[str] = []
        self._kept = StoryLinks._reached_now

    def __enter__(self) -> list[str]:
        files, kept = self.files, self._kept

        def counting(links, step, body, before):
            files.append(step.source.file)
            return kept(links, step, body, before)

        StoryLinks._reached_now = counting
        return files

    def __exit__(self, *_exc) -> None:
        StoryLinks._reached_now = self._kept


class _ObservationsLinked:
    """The file of each step whose examples the Stories read links again while it holds."""

    def __init__(self) -> None:
        self.files: list[str] = []
        self._kept = ExampleObservations._link_step

    def __enter__(self) -> list[str]:
        files, kept = self.files, self._kept

        def counting(observations, step):
            files.append(step.source.file)
            return kept(observations, step)

        ExampleObservations._link_step = counting
        return files

    def __exit__(self, *_exc) -> None:
        ExampleObservations._link_step = self._kept


class _Counted:
    """How many times a method of a class is called while it holds, such as each step whose term links are read."""

    def __init__(self, owner: type, name: str) -> None:
        self.calls = 0
        self._owner, self._name = owner, name
        self._kept = getattr(owner, name)

    def __enter__(self) -> "_Counted":
        counted, kept = self, self._kept

        def counting(*arguments, **named):
            counted.calls += 1
            return kept(*arguments, **named)

        setattr(self._owner, self._name, counting)
        return self

    def __exit__(self, *_exc) -> None:
        setattr(self._owner, self._name, self._kept)


class _Asked:
    """The steps and the examples whose links to the code a refresh weighed, while it holds: each one asked whether its
    change reaches it, linked again or not."""

    def __init__(self) -> None:
        self.steps: list[str] = []
        self.examples: list[str] = []
        self._kept = StoryLinks._links_step
        self._kept_code = RelinkedSteps.links_code_of

    def __enter__(self) -> "_Asked":
        asked, kept, kept_code = self, self._kept, self._kept_code

        def counting(links, step):
            asked.steps.append(step.node_id)
            return kept(links, step)

        def counting_code(relinked, node, code, may_name=None):
            if node.type == "Example":
                asked.examples.append(node.node_id)
            return kept_code(relinked, node, code, may_name)

        StoryLinks._links_step = counting
        RelinkedSteps.links_code_of = counting_code
        return self

    def __exit__(self, *_exc) -> None:
        StoryLinks._links_step = self._kept
        RelinkedSteps.links_code_of = self._kept_code


def _writing(project: BookshopWorkingCopy, files: list, names: tuple) -> bool:
    """Whether one of files, named from project's root, writes one of names as a word."""
    for file in files:
        path = project.root / file
        if file and path.is_file() and not set(names).isdisjoint(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", path.read_text(encoding="utf-8"))):
            return True
    return False


def _steps_of_files_writing(project: BookshopWorkingCopy, names: tuple) -> set[str]:
    """The steps of each story one of whose files writes one of names: its scenarios file, its story test, or the story
    test that gives its steps their code."""
    tree = StoryTree.of_graph(project.graph)
    found = set()
    for story in project.stories.nodes("Story"):
        files = [*tree.files_writing(story)]
        steps = [step for scenario in [*tree.scenarios(story)] for step in tree.written_steps(scenario)] + tree.background_steps(story)
        files += [story_file_of(step) for step in steps]
        if _writing(project, files, names):
            found |= {step.node_id for step in steps}
    return found


def _examples_of_files_writing(project: BookshopWorkingCopy, names: tuple) -> set[str]:
    """The examples read from a file that writes one of names."""
    return {example.node_id for example in project.stories.nodes("Example") if _writing(project, [example.source.file], names)}


def _whole_read(project: BookshopWorkingCopy) -> dict:
    """The state a whole read of project's files as they are now leaves, from nothing."""
    graph = Graph()
    graph.load_files(str(project.root), list(PRACTICES), ["."])
    return graph_state(graph)


def _story_tests_reaching(project: BookshopWorkingCopy, file: str) -> set[str]:
    """The steps of each story test one of whose steps links to a node read from file: a refresh that drops that node
    links each step of such a test again."""
    steps = [node for kind in ("Given", "When", "Then") for node in project.stories.nodes(kind)]
    tests = {step.source.file for step in steps for edge in project.graph.edges.from_parent("invokes", step) if (edge.child.source.file or "").replace("\\", "/") == file}
    return {step.node_id for step in steps if step.source.file in tests}


def _thens_of(project: BookshopWorkingCopy, file: str) -> int:
    """How many Thens Stories holds read from file."""
    return len([node for node in project.stories.nodes("Then") if node.source.file == file])


def _steps(project: BookshopWorkingCopy) -> int:
    """How many steps Stories holds."""
    return sum(len(project.stories.nodes(kind)) for kind in ("Given", "When", "Then"))


# The Bookshop working copy is read whole once; each context edits it further, refreshes, and compares the refreshed
# graph with a whole read of the files as they are then.
with description("a Bookshop working copy whose graph is refreshed after an edit") as self:
    with before.all:
        self.project = BookshopWorkingCopy()

    with after.all:
        self.project = None

    with context("that adds a field to a class no step names"):
        with before.all:
            with _Counted(ModelHeadings, "links_of") as self.term_links_read:
                self.counted = _edited(self.project, _ORDER_PAID, "    deliveryAddress: Address\n", "    deliveryAddress: Address\n    paidAt: Instant\n")
            self.differences = state_differences(graph_state(self.project.graph), _whole_read(self.project))

        with it("should link no step to the code again"):
            expect(self.counted.code).to(equal([]))

        with it("should link no step to the model documents again"):
            expect(self.counted.terms).to(equal([]))

        # Card 6a49c46a2354: every step's domain-term links were read on every refresh of Stories to learn none leads to
        # a model document the refresh read, 18,164 links and about 0.07 s of a code file or story map edited by hand.
        with it("should read no step's domain-term links when it read no model document"):
            expect(self.term_links_read.calls).to(equal(0))

        with it("should hold what a whole read of the same files holds"):
            expect(self.differences).to(equal({}))

    with context("that renames an operation steps invoke"):
        with before.all:
            self.counted = _edited(self.project, _ORDER, "    def pack(self) -> None:", "    def pack_up(self) -> None:")
            self.differences = state_differences(graph_state(self.project.graph), _whole_read(self.project))

        with it("should link again fewer steps than Stories holds"):
            expect(len(set(self.counted.code))).to(be_below(_steps(self.project)))

        with it("should link again a step that called the renamed operation"):
            calling = [node.node_id for kind in ("Given", "When", "Then") for node in self.project.stories.nodes(kind) if ".pack()" in str(node.get_fact("body_text") or "")]
            expect(bool(calling) and set(calling) <= set(self.counted.code)).to(equal(True))

        with it("should hold what a whole read of the same files holds"):
            expect(self.differences).to(equal({}))

    with context("that renames a heading of the domain model steps link to"):
        with before.all:
            self.counted = _edited(self.project, _DOMAIN_MODEL, "### Book\n", "### Volume\n")
            self.differences = state_differences(graph_state(self.project.graph), _whole_read(self.project))

        with it("should link again to the model fewer steps than Stories holds"):
            expect(len(set(self.counted.terms))).to(be_below(_steps(self.project)))

        with it("should hold what a whole read of the same files holds"):
            expect(self.differences).to(equal({}))

    # Card 74623e2c9bba (#187): a refresh of one code file linked again every step whose code named any class or member
    # the file declares, such as a step reading another class's total, so a refresh of one file of a large repository
    # linked nearly every step. A body changed with every name kept reaches no node it did not reach before.
    with context("that changes the body of an operation steps invoke, keeping every name the file declares"):
        with before.all:
            self.reaching = _story_tests_reaching(self.project, _ORDER)
            self.counted = _edited(self.project, _ORDER, '        self.status = "packed"\n', '        self.status = "packed"  # packed now\n')
            self.differences = state_differences(graph_state(self.project.graph), _whole_read(self.project))

        with it("should link again only the steps of story tests whose steps reached the file's code"):
            expect(set(self.counted.code) - self.reaching).to(equal(set()))

        with it("should hold what a whole read of the same files holds"):
            expect(self.differences).to(equal({}))

    # Card 2f5349326f11: a refresh that added a method linked again only the steps naming it, but to find them put
    # together, for every one of 10 900 steps of this repository, the code of the steps before it and of its story test
    # above it, 2.5 s of a 12 s refresh. A step none of whose texts holds the name at all cannot name it in its code.
    with context("that adds an operation under a name no story test or step writes"):
        with before.all:
            with _CodeBefore() as self.code_before:
                self.counted = _edited(self.project, _ORDER, "    def pack_up(self) -> None:", "    def weigh_parcel(self) -> int:\n        return 1\n\n    def pack_up(self) -> None:")
            self.differences = state_differences(graph_state(self.project.graph), _whole_read(self.project))

        with it("should put together the code before only the steps it links again"):
            expect(set(self.code_before) - set(self.counted.code)).to(equal(set()))

        with it("should hold what a whole read of the same files holds"):
            expect(self.differences).to(equal({}))

    # Card 2f5349326f11: a class that comes to declare a member name another class declares, which steps call on that
    # other class, as the event of an order paid loading itself beside the repository that loads orders, changes nothing
    # those steps reach; linking again every step that writes the word took most of ten seconds of a refresh of this
    # repository.
    with context("that adds an operation under a name steps call on another class"):
        with before.all:
            self.loading = [node.node_id for kind in ("Given", "When", "Then") for node in self.project.stories.nodes(kind) if ".load(" in str(node.get_fact("body_text") or "")]
            self.counted = _edited(self.project, _ORDER_PAID, "        self.deliveryAddress = deliveryAddress\n", "        self.deliveryAddress = deliveryAddress\n\n    def load(self) -> None:\n        return None\n")
            self.differences = state_differences(graph_state(self.project.graph), _whole_read(self.project))

        with it("should link again none of the steps that load an order from the repository"):
            expect(bool(self.loading) and set(self.loading) & set(self.counted.code)).to(equal(set()))

        with it("should hold what a whole read of the same files holds"):
            expect(self.differences).to(equal({}))

    # Card d0a4d2f67de2: every shared story file names each of its step functions _, so a refresh that read one such file
    # for the first time, as opening its story in the Knowledge Graph does, declared _ more times than before and weighed
    # every step of every other shared story file, all of which write the word; with 300 stories open each first open of
    # one took 0.8 s and grew with every story opened. A story test that neither imports the file nor sits beside it
    # cannot mean a function that file declares.
    with context("that reads a new shared story file of another sub-epic, its step functions named _ as in every shared story file"):
        with before.all:
            self.fulfilling = [node.node_id for kind in ("Given", "When", "Then") for node in self.project.stories.nodes(kind) if (node.source.file or "").endswith("fulfil-order.story.shared.py")]
            (self.project.root / _SEARCH_SHARED).write_text(_SEARCH_SHARED_TEXT, encoding="utf-8")
            with _Asked() as self.asked:
                self.project.graph.refresh([_SEARCH_SHARED])
            self.differences = state_differences(graph_state(self.project.graph), _whole_read(self.project))

        with it("should weigh none of the steps of the shared story file of Fulfil Order"):
            expect(bool(self.fulfilling) and set(self.fulfilling) & set(self.asked.steps)).to(equal(set()))

        with it("should hold what a whole read of the same files holds"):
            expect(self.differences).to(equal({}))

    # Card 2f5349326f11: every refresh linked every step of this repository to the examples it observes, 15,926 lookups
    # and about a second of a story test edited by hand, though a kept step observes what it observed.
    with context("that rewords a Then of one story test"):
        with before.all:
            with _ObservationsLinked() as self.observing, _FoldersAsked(self.project) as self.folders, _Counted(ExampleObservations, "_givens_of") as self.givens_found:
                self.counted = _edited(self.project, _SUBMIT_ORDER, 'with then("the Bookshop refuses with \\"the cart is empty\\"")', 'with then("the Bookshop refuses, saying \\"the cart is empty\\"")')
            self.differences = state_differences(graph_state(self.project.graph), _whole_read(self.project))

        with it("should link only that story test's steps to the examples they observe"):
            expect(sorted(set(self.observing))).to(equal([_SUBMIT_ORDER]))

        # Card 6a49c46a2354: the Givens of every Then of every story were found to learn none was read again, about
        # 0.04 s of every refresh of Stories on this repository.
        with it("should find the Givens only of the Thens of the story test it read again"):
            expect(self.givens_found.calls).to(be_below(_thens_of(self.project, _SUBMIT_ORDER) + 1))

        # Card a9d45fb6a011: whether the refresh read a step's model document again was worked out from the document's
        # folders for every link of every step, about 0.1 s of a story test edited by hand on this repository.
        with it("should ask the folders of the domain model its steps link to once"):
            expect(self.folders.asked).to(be_below(2))

        with it("should hold what a whole read of the same files holds"):
            expect(self.differences).to(equal({}))

    # Card 3f1a7a65122c: a step reworded in a scenarios file read again every story file of its sub-epic, which share an
    # examples module, and worked out the calls of each of their 694 steps from its code again, about 6 s of a validate.
    # A step read again from code just as it was reaches what it reached.
    with context("that writes a story test again just as it was"):
        with before.all:
            with _ReachedNow() as self.reached_now:
                self.counted = _edited(self.project, _PACK_ORDER, "with when(", "with when(")
            self.differences = state_differences(graph_state(self.project.graph), _whole_read(self.project))

        with it("should link its steps again"):
            expect(len(self.counted.code)).to(be_above(0))

        with it("should work out no step's calls from its code again"):
            expect(self.reached_now).to(equal([]))

        with it("should hold what a whole read of the same files holds"):
            expect(self.differences).to(equal({}))

    with context("that rewords a Then of a story test"):
        with before.all:
            with _ReachedNow() as self.reached_now:
                _edited(self.project, _PACK_ORDER, 'with then("the Bookshop refuses with \\"order 1002 is not paid\\"")', 'with then("the Bookshop refuses, saying \\"order 1002 is not paid\\"")')
            self.differences = state_differences(graph_state(self.project.graph), _whole_read(self.project))

        with it("should work out the calls of that story test's steps from their code again"):
            expect(sorted(set(self.reached_now))).to(equal([_PACK_ORDER]))

        with it("should hold what a whole read of the same files holds"):
            expect(self.differences).to(equal({}))

    # Card 3f1a7a65122c: a step of a scenarios file no story test writes in code kept, as the digest of what its link
    # read, the file's text as Clean Engineering's member answers first read it, so the first refresh after a step of
    # the file was reworded held the text before the rewording and a whole read the text after
    # (graph_incremental_heavy_spec). The working copy is read whole again, so no refresh before it read the file.
    with context("that is read whole and then rewords a Then of a scenarios file no story test writes in code"):
        with before.all:
            self.project = BookshopWorkingCopy()
            _edited(self.project, _CHANGE_QUANTITY, "*Then* the Cart total is <total>", "*Then* the Cart totals <total>")
            self.differences = state_differences(graph_state(self.project.graph), _whole_read(self.project))

        with it("should hold what a whole read of the same files holds"):
            expect(self.differences).to(equal({}))

    # Card b1c079246c8a: a refresh after a code change asked every step of every story whether its code named a name the
    # change declared a different number of times, 8,301 steps and 0.04 to 0.33 s on this repository, to link the few
    # that do. Only a step whose texts, its scenario's or its story test's write such a name can name it.
    with context("that renames an operation steps invoke, counting the steps it asks"):
        with before.all:
            with _Asked() as self.asked:
                _edited(self.project, _ORDER, "    def pack_up(self) -> None:", "    def pack(self) -> None:")
            self.writing = _steps_of_files_writing(self.project, ("pack", "pack_up"))
            self.differences = state_differences(graph_state(self.project.graph), _whole_read(self.project))

        with it("should ask only the steps of files that write the old name or the new one"):
            expect(set(self.asked.steps) - self.writing).to(equal(set()))

        with it("should ask fewer steps than Stories holds"):
            expect(len(set(self.asked.steps))).to(be_below(_steps(self.project)))

        with it("should ask only the examples of files that write the old name or the new one"):
            expect(set(self.asked.examples) - _examples_of_files_writing(self.project, ("pack", "pack_up"))).to(equal(set()))

        with it("should hold what a whole read of the same files holds"):
            expect(self.differences).to(equal({}))

    # Card b1c079246c8a: the names each step writes are kept from one refresh to the next, so a step reworded since must
    # be found under the names it writes now.
    with context("that writes in a story test a call no class declares, then adds the operation it calls"):
        with before.all:
            _edited(self.project, _PACK_ORDER, '            orders.load("1001").pack()\n', '            orders.load("1001").pack()\n            orders.load("1001").seal()\n')
            with _Asked() as self.asked:
                _edited(self.project, _ORDER, "    def pack(self) -> None:", "    def seal(self) -> None:\n        return None\n\n    def pack(self) -> None:")
            self.sealing = [node.node_id for kind in ("Given", "When", "Then") for node in self.project.stories.nodes(kind) if ".seal()" in str(node.get_fact("body_text") or "")]
            self.differences = state_differences(graph_state(self.project.graph), _whole_read(self.project))

        with it("should ask the step that writes the call"):
            expect(bool(self.sealing) and set(self.sealing) <= set(self.asked.steps)).to(equal(True))

        with it("should hold what a whole read of the same files holds"):
            expect(self.differences).to(equal({}))

    # Card a3160cd96bba: a member whose code changes while it answers the class it answered retypes nothing, so the
    # refresh weighs no step for it and leaves Stories as it was.
    with context("that changes how the repository loads an order, still loading an order"):
        with before.all:
            with _Counted(StoryLinks, "link") as self.stories_linked, _Counted(RelinkedSteps, "reaches_retyped") as self.weighed:
                _edited(self.project, _ORDER, "        return self._orders[number]\n", "        return self._orders[str(number)]\n")
            self.differences = state_differences(graph_state(self.project.graph), _whole_read(self.project))

        with it("should weigh no step for a member answering another class"):
            expect(self.weighed.calls).to(equal(0))

        with it("should link no step or example of Stories again"):
            expect(self.stories_linked.calls).to(equal(0))

        with it("should hold what a whole read of the same files holds"):
            expect(self.differences).to(equal({}))

    # Card 155125af8de0: a step that calls a member on what another member answers, as packing the order the repository
    # loads, kept its call on the class the member answered before the member came to answer another class that
    # declares the same member, since nothing the step writes is declared a different number of times.
    with context("that comes to load, in place of an order, a parcel that is packed too"):
        with before.all:
            (self.project.root / _PARCEL).write_text("class Parcel:\n    def pack(self) -> None:\n        return None\n", encoding="utf-8")
            self.project.graph.refresh([_PARCEL])
            order = self.project.root / _ORDER
            loading = order.read_text(encoding="utf-8").replace("-> Order:\n        return self._orders", "-> Parcel:\n        return self._orders")
            order.write_text(loading.replace("from __future__ import annotations\n", "from __future__ import annotations\n\nfrom src.bookshop.parcel import Parcel\n", 1), encoding="utf-8")
            self.project.graph.refresh([_ORDER])
            self.packing = [node for kind in ("Given", "When", "Then") for node in self.project.stories.nodes(kind) if 'orders.load("1001").pack()' in str(node.get_fact("body_text") or "")]
            self.differences = state_differences(graph_state(self.project.graph), _whole_read(self.project))

        with it("should link the step that packs what the repository loads to the parcel's pack"):
            packed = {edge.child.source.file for step in self.packing for edge in self.project.graph.edges.from_parent("invokes", step) if edge.child.name == "pack"}
            expect(packed).to(equal({_PARCEL}))

        with it("should hold what a whole read of the same files holds"):
            expect(self.differences).to(equal({}))

    # Card a3160cd96bba: a member that writes no return type comes to answer another class by its body alone, which
    # changes no fact Stories reads of Clean Engineering, so Stories was not read again and the step kept the order's pack.
    with context("that loads with no return type, building an order, then comes to build a parcel"):
        with before.all:
            _edited(self.project, _ORDER, "    def load(self, number: str) -> Parcel:\n        return self._orders[str(number)]\n", "    def load(self, number: str):\n        return Order(number, 0)\n")
            _edited(self.project, _ORDER, "        return Order(number, 0)\n", "        return Parcel()\n")
            self.packing = [node for kind in ("Given", "When", "Then") for node in self.project.stories.nodes(kind) if 'orders.load("1001").pack()' in str(node.get_fact("body_text") or "")]
            self.differences = state_differences(graph_state(self.project.graph), _whole_read(self.project))

        with it("should link the step that packs what the repository loads to the parcel's pack"):
            packed = {edge.child.source.file for step in self.packing for edge in self.project.graph.edges.from_parent("invokes", step) if edge.child.name == "pack"}
            expect(packed).to(equal({_PARCEL}))

        with it("should hold what a whole read of the same files holds"):
            expect(self.differences).to(equal({}))


# Seed: the graph's sample working copy, with a desk whose open builds a till of the customer module, and a step of the
# Onboard A Customer epic that resets what the desk opens (card a3160cd96bba).
_SAMPLE = Path(__file__).resolve().parents[4] / "harness" / "graph" / "_examples" / "input"
_DESK = "src/account-credentials/desk.ts"
_DESK_OPENING = "import { Till } from '../customer/till';\nimport { Drawer } from '../onboarding/drawer';\n\nexport class Desk {\n  open() {\n    return new {opened}();\n  }\n}\n"
_SHARED_STEPS = "tests/onboard-a-customer/authenticate-user/authenticate_user.story.shared.ts"


def _uses(graph: Graph) -> list:
    """Each module each epic uses, by the epic's name and the module's."""
    return sorted((edge.parent.name, edge.child.name) for edge in graph.practices.named("stories").reading.in_graph.edge_index.of("uses"))


def _used_by(graph: Graph) -> list:
    """Each epic each module is used by, by the module's name and the epic's."""
    return sorted((edge.parent.name, edge.child.name) for edge in graph.practices.named("clean_engineering").reading.in_graph.edge_index.of("usedBy") if edge.child.practice.key == "stories")


with description("an epic whose step comes to call into another module after a refresh"):
    with before.all:
        self.folder = SPEC_FOLDERS.temporary()
        root = Path(self.folder.name) / "sample"
        shutil.copytree(_SAMPLE, root)
        (root / "src/customer/till.ts").write_text("export class Till {\n  reset(): void {}\n}\n", encoding="utf-8")
        (root / "src/onboarding/drawer.ts").write_text("export class Drawer {\n  reset(): void {}\n}\n", encoding="utf-8")
        (root / _DESK).write_text(_DESK_OPENING.replace("{opened}", "Till"), encoding="utf-8")
        shared = root / _SHARED_STEPS
        text = shared.read_text(encoding="utf-8").replace("import { scenario,", "import { Desk } from '@src/account-credentials/desk';\nimport { scenario,", 1)
        shared.write_text(text.replace("      accountCredentials = accountCredentialsRepository.new();\n", "      accountCredentials = accountCredentialsRepository.new();\n      new Desk().open().reset();\n", 1), encoding="utf-8")
        self.graph = Graph()
        self.graph.load_files(str(root), ["clean_engineering", "stories"], ["."])
        (root / _DESK).write_text(_DESK_OPENING.replace("{opened}", "Drawer"), encoding="utf-8")
        self.graph.refresh([str(root / _DESK)])
        self.whole = Graph()
        self.whole.load_files(str(root), ["clean_engineering", "stories"], ["."])

    with after.all:
        self.graph = self.whole = None
        self.folder.cleanup()

    with it("should use only the modules a step of its tree calls into now"):
        expect(_uses(self.graph)).to(equal(_uses(self.whole)))

    with it("should leave each module used only by the epics whose steps call into it now"):
        expect(_used_by(self.graph)).to(equal(_used_by(self.whole)))
