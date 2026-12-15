"""The ways a project reaches code other than by a call or an import, as its ``.context/config.json`` names them under
``code_reach``: the operations and classes each way reaches, which every rule that asks whether code is used reads. A
project that names none reaches code only by calls and imports. Each project is read once, through the real
working-copy build, for the examples that look at it."""

import gc
import json
import time
from pathlib import Path

from expects import be_below, equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.source_code import code_reach
from cdd_guidance.practices.source_code.code_reach import CodeReach, KeptCodeFiles, WaysCodeIsReached
from harness.graph.graph import Graph
from harness.graph.kept_scans import KeptScans
from harness.graph.rule_fixture import RuleFixture
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# The project's ways of reaching code, one of each kind, as its config names them.
_WAYS = {
    "publishing_decorators": ["agent_tool", "agent_toolset: for_call", "data_field"],
    "registries": ["CATALOGUE.register"],
    "scanned_bases": ["GraphOverlay", "Component: render, componentDidCatch"],
    "entry_points": ["*.py:main"],
    "naming_conventions": ["^on_"],
    "generated_adapters": ["adapters/*.py"],
    "instruction_files": ["recipes/*.md"],
}
# How many classes the timed example reads, a quarter of them, and how much longer the whole may take than the quarter:
# time that grows with the code takes about four times as long, time that grows with its square sixteen times.
_GROWN = 200
_QUARTER = _GROWN // 4
_ABOUT_FOUR_TIMES = 8


def _fastest(read, times: int = 3) -> float:
    """The fewest seconds read takes in times runs, with Python's collection of other examples' objects held off."""
    took = []
    gc.disable()
    try:
        for _ in range(times):
            start = time.perf_counter()
            read()
            took.append(time.perf_counter() - start)
    finally:
        gc.enable()
    return min(took)


# Code reached each way, beside a helper of each class that nothing reaches.
_SHOP = """
from tools import agent_tool, agent_toolset


@agent_toolset
class Shop:
    @agent_tool
    def open_shop(self):
        return "open"

    def on_close(self):
        return "closed"

    def tidy(self):
        return 0


def main():
    return Shop().open_shop()
"""
_PRACTICES = """
class Practice:
    def instructions(self):
        ...


class Bookshop(Practice):
    def instructions(self):
        return "sell books"

    def price(self):
        return 1


class Leftover:
    def unused(self):
        return 0


CATALOGUE.register(Bookshop)
"""
_OVERLAYS = """
class GraphOverlay:
    def read(self, graph):
        ...

    @property
    def label(self):
        ...


class OrdersOverlay(GraphOverlay):
    def read(self, graph):
        return graph

    @property
    def label(self):
        return "orders"

    def tally(self):
        return 0
"""
_ADAPTER = """
class OrdersClient:
    def orders(self):
        return []
"""
# A view that extends a framework's base from outside the code read, which names the members the framework calls on it.
_VIEW = """
from react import Component


class CartView(Component):
    def render(self):
        return self.heading()

    def heading(self):
        return "cart"


class Tracking:
    def componentDidCatch(self, error):
        return error

    def tracked(self):
        return 0


class TrackedView(Tracking, Component):
    def render(self):
        return "tracked"
"""
# A toolset base whose for_call the framework calls on each toolset the decorator joins with its own base.
_PROBES = """
from tools import agent_toolset


class Probe:
    def for_call(self, call):
        return Probe()

    def probe_helper(self):
        return 1


@agent_toolset
class OrdersProbe(Probe):
    def orders_probed(self):
        return 0
"""
# A card whose base publishes a property as data, which a generated adapter reads through the base on every card.
_CARDS = """
from tools import data_field


class Card:
    @property
    @data_field
    def last_activity(self) -> str:
        ...


class Ticket(Card):
    @property
    def last_activity(self) -> str:
        return "today"

    @property
    def age(self) -> int:
        return 0
"""
# Canvas versions whose operations a recipe tells the agent to call, beside one the recipe only mentions in prose.
_VERSIONS = """
def stamp(name):
    return name


class CanvasVersion:
    def publish_at(self, url):
        return url

    def release(self, name):
        return name

    def retire(self):
        return 0
"""
_RECIPE = """Publish the version under `versions.stamp(name)` and keep its link with `version.publish_at(url)`.
Keep a version as a release with `CanvasVersion.release`. Never retire a published version by hand.
"""
_FILES = {"versions.py": _VERSIONS, "recipes/canvas.md": _RECIPE, "cards.py": _CARDS, "probes.py": _PROBES, "shop.py": _SHOP, "practices.py": _PRACTICES, "overlays.py": _OVERLAYS, "adapters/orders_client.py": _ADAPTER, "cart_view.py": _VIEW}


def _reached(files: dict[str, str]) -> tuple[list[str], list[str]]:
    """The names of the operations and the classes the project's ways reach, read from files."""
    fixture = RuleFixture(CleanEngineering, files)
    reading = fixture.practice.reading
    reach = CodeReach.of(reading.graph)
    operations = reach.operations([*reading.in_graph.nodes("Operation"), *reading.in_graph.nodes("Property")])
    classes = reach.classes(reading.in_graph.nodes("OoadClass"))
    return sorted(node.name for node in operations), sorted(node.name for node in classes)


class _AskedAfterRefresh:
    """What the ways reach after the project is read whole, asked once, and one file is written again and refreshed: the
    files whose members were worked out again, the names of the members reached, and those working every member out
    again reaches."""

    def __init__(self, file: str, text: str) -> None:
        fixture = RuleFixture(CleanEngineering, {**_FILES, ".context/config.json": json.dumps({"code_reach": _WAYS})})
        reading = fixture.practice.reading
        members = lambda: [*reading.in_graph.nodes("Operation"), *reading.in_graph.nodes("Property")]
        CodeReach.of(reading.graph).reached_in(reading.in_graph)
        (fixture.root / file).write_text(text, encoding="utf-8")
        worked_out: list[str] = []
        reaches = CodeReach._reaches_operation
        CodeReach._reaches_operation = lambda reach, member, names: (worked_out.append(member.source.file), reaches(reach, member, names))[1]
        try:
            # The refresh's checks of unused code ask what the ways reach.
            reading.graph.refresh([str(fixture.root / file)])
            self.reached = sorted(node.name for node in CodeReach.of(reading.graph).operations(members()))
        finally:
            CodeReach._reaches_operation = reaches
        self.worked_out = sorted(set(worked_out))
        fresh = CodeReach(reading.graph, WaysCodeIsReached(_WAYS))
        CodeReach._ANSWERS.pop(reading.graph, None)
        self.fresh = sorted(node.name for node in fresh.operations(members()))


with description("the ways a project reaches code") as self:
    with context("that its config names"):
        with before.all:
            self.operations, self.classes = _reached({**_FILES, ".context/config.json": json.dumps({"code_reach": _WAYS})})

        with it("should reach the operation or property each way names, and none of the helpers beside them"):
            expect(self.operations).to(equal(["componentDidCatch", "for_call", "instructions", "label", "last_activity", "last_activity", "main", "on_close", "open_shop", "orders", "publish_at", "read", "release", "render", "render", "stamp"]))

        with it("should reach the class each way names, and not the class nothing reaches"):
            expect(self.classes).to(equal(["Bookshop", "CartView", "OrdersClient", "OrdersOverlay", "OrdersProbe", "Shop", "TrackedView"]))

    # Card 2f5349326f11: every way of reaching a member asks for its decorators, and a refresh asks each way of each of
    # tens of thousands of members.
    with context("that its config names, asked about every member twice"):
        with before.all:
            fixture = RuleFixture(CleanEngineering, {**_FILES, ".context/config.json": json.dumps({"code_reach": _WAYS})})
            reading = fixture.practice.reading
            reach = CodeReach.of(reading.graph)
            members = [*reading.in_graph.nodes("Operation"), *reading.in_graph.nodes("Property")]
            runs = []
            run = reach._decorator_run
            reach._decorator_run = lambda lines, index, step: runs.append(index) or run(lines, index, step)
            reach.operations(members)
            reach.operations(members)
            # Each node's decorators are read up from its line and down from it: two runs for each member and class.
            self.read_once = 2 * (len(members) + len(reading.in_graph.nodes("OoadClass")))
            self.runs = runs

        with it("should read the decorators of each member, and of each class it asks about, once"):
            expect(len(self.runs)).to(be_below(self.read_once + 1))

    # Another chat can delete a code file between the project's listing and its read, as a scratch spec run by a robot.
    with context("that its config names, with a code file deleted after it was listed"):
        with before.all:
            listed = KeptScans.files
            KeptScans.files = lambda kept, scope, root, suffixes=None: (*listed(kept, scope, root, suffixes), Path(root) / "gone_since_listed.py")
            try:
                self.operations, self.classes = _reached({**_FILES, ".context/config.json": json.dumps({"code_reach": _WAYS})})
            finally:
                KeptScans.files = listed

        with it("should reach what the files still there reach, reading the deleted file as nothing"):
            expect(self.operations).to(equal(["componentDidCatch", "for_call", "instructions", "label", "last_activity", "last_activity", "main", "on_close", "open_shop", "orders", "publish_at", "read", "release", "render", "render", "stamp"]))

    # A refresh asks which of every property the ways reach (#157): each property's class is found in a map made once,
    # so four times the properties are read in about four times the time, not sixteen.
    with context("that its config names, over code of many classes each holding a property"):
        with before.all:
            def properties_read(count: int):
                text = "".join(f"class Till{each}:\n    @property\n    def total(self) -> int:\n        return {each}\n\n\n" for each in range(count))
                fixture = RuleFixture(CleanEngineering, {"tills.py": text, ".context/config.json": json.dumps({"code_reach": _WAYS})})
                reading = fixture.practice.reading
                return reading.graph, reading.in_graph.nodes("Property")

            self.tills = {count: properties_read(count) for count in (_GROWN, _QUARTER)}

        with it("should read four times the properties in about four times the time"):
            took = lambda count: _fastest(lambda: CodeReach(self.tills[count][0], WaysCodeIsReached.from_project(self.tills[count][0].folder)).operations(self.tills[count][1]))
            expect(took(_GROWN) / took(_QUARTER)).to(be_below(_ABOUT_FOUR_TIMES))

    # A refresh of one file asks the ways again over the whole graph (#187, card d66cdab2e077): reading every code file
    # of a large repository again for its decorators and registry calls took seconds of every refresh, whatever file
    # changed, so what each file holds is kept from the last ask, and only a file whose text changed since is read again.
    with context("that its config names, asked again after one file changed"):
        with before.all:
            fixture = RuleFixture(CleanEngineering, {**_FILES, ".context/config.json": json.dumps({"code_reach": _WAYS})})
            reading = fixture.practice.reading

            def ask():
                reach = CodeReach.of(reading.graph)
                reach.operations([*reading.in_graph.nodes("Operation"), *reading.in_graph.nodes("Property")])
                return reach.classes(reading.in_graph.nodes("OoadClass"))

            ask()
            (fixture.root / "practices.py").write_text(_PRACTICES + "\n\nCATALOGUE.register(Leftover)\n", encoding="utf-8")
            # The refresh of the changed file holds its nodes again, which counts a change of what the graph holds.
            reading.graph.build.changed()
            read: list[str] = []
            kept = code_reach._text_still_there
            code_reach._text_still_there = lambda path: (read.append(Path(path).name), kept(path))[1]
            try:
                self.classes = sorted(node.name for node in ask())
            finally:
                code_reach._text_still_there = kept
            self.read = sorted(set(read))
            self.fixture = fixture

        with it("should read again only the file that changed"):
            expect(self.read).to(equal(["practices.py"]))

        with it("should reach the class the changed file registers now"):
            expect("Leftover" in self.classes).to(equal(True))

    # Card 2f5349326f11: a refresh of one file asked each of this repository's 3,500 code files whether it changed, for
    # the names its registry calls list, a quarter of the TDD overlay's read; a refresh names the files it changed.
    with context("that its config names, asked again after a refresh names the one file that changed"):
        with before.all:
            fixture = RuleFixture(CleanEngineering, {**_FILES, ".context/config.json": json.dumps({"code_reach": _WAYS})})
            reading = fixture.practice.reading
            CodeReach.of(reading.graph).classes(reading.in_graph.nodes("OoadClass"))
            (fixture.root / "practices.py").write_text(_PRACTICES + "\n\nCATALOGUE.register(Leftover)\n", encoding="utf-8")
            asked: list[str] = []
            names_in = code_reach._RegisteredNames._names_in
            code_reach._RegisteredNames._names_in = lambda kept, path, files: (asked.append(Path(path).name), names_in(kept, path, files))[1]
            try:
                reading.graph.refresh([str(fixture.root / "practices.py")])
                self.classes = sorted(node.name for node in CodeReach.of(reading.graph).classes(reading.in_graph.nodes("OoadClass")))
            finally:
                code_reach._RegisteredNames._names_in = names_in
            self.asked = sorted(set(asked))

        with it("should read the registry calls of only the file the refresh names"):
            expect(self.asked).to(equal(["practices.py"]))

        with it("should reach the class the named file registers now"):
            expect("Leftover" in self.classes).to(equal(True))

    # Card 2f5349326f11: the TDD overlay and the code-use checks both ask what the ways reach on every refresh, and each
    # worked it out again over tens of thousands of members, about half a second each on this repository.
    with context("that its config names, asked again while the graph holds the same nodes and edges"):
        with before.all:
            self.fixture = RuleFixture(CleanEngineering, {**_FILES, ".context/config.json": json.dumps({"code_reach": _WAYS})})
            self.reading = self.fixture.practice.reading
            self.graph = self.reading.graph

        with it("should answer what it worked out the first time"):
            expect(CodeReach.of(self.graph) is CodeReach.of(self.graph)).to(equal(True))

        with it("should answer the members it reached the first time, without working them out again"):
            reach = CodeReach.of(self.graph)
            first = reach.reached_in(self.reading.in_graph)
            asked = []
            operations = reach.operations
            reach.operations = lambda members: asked.append(members) or operations(members)
            try:
                again = reach.reached_in(self.reading.in_graph)
            finally:
                del reach.operations
            expect((again == first, asked)).to(equal((True, [])))

        with it("should keep it while only a node's facts change, as the TDD overlay records whether a test reaches each operation"):
            reach = CodeReach.of(self.graph)
            self.reading.in_graph.nodes("Operation")[0].set_fact("reached_by_a_test", True)
            expect(CodeReach.of(self.graph) is reach).to(equal(True))

        with it("should work it out again once a node is held or dropped"):
            reach = CodeReach.of(self.graph)
            self.graph.build.changed()
            expect(CodeReach.of(self.graph) is reach).to(equal(False))

        with it("should work it out again once the config names other ways"):
            reach = CodeReach.of(self.graph)
            (self.fixture.root / ".context" / "config.json").write_text(json.dumps({"code_reach": {**_WAYS, "naming_conventions": ["^off_"]}}), encoding="utf-8")
            try:
                expect(CodeReach.of(self.graph) is reach).to(equal(False))
            finally:
                (self.fixture.root / ".context" / "config.json").write_text(json.dumps({"code_reach": _WAYS}), encoding="utf-8")

    # Card 2f5349326f11: a refresh reads one file again, and every node of the rest is the node it was, so a member
    # whose class and the classes around it are the same nodes keeps what the ways reached of it; a node read again
    # under the identity of one it replaces, holding the decorators that one held, takes its answer, so a comment added
    # to a file works out none of its members again.
    with context("that its config names, asked again after a refresh of one file"):
        with context("that adds a comment above its classes, moving their lines"):
            with before.all:
                self.asked = _AskedAfterRefresh("shop.py", _SHOP.replace("@agent_toolset", "# a shop of one till\n@agent_toolset"))

            with it("should work out no member again"):
                expect(self.asked.worked_out).to(equal([]))

            with it("should reach what working every member out again reaches"):
                expect(self.asked.reached).to(equal(self.asked.fresh))

        with context("that publishes one more of its operations"):
            with before.all:
                self.asked = _AskedAfterRefresh("shop.py", _SHOP.replace("    def tidy", "    @agent_tool\n    def tidy"))

            with it("should work out again only the members of the file read again"):
                expect(self.asked.worked_out).to(equal(["shop.py"]))

            with it("should reach the operation published now"):
                expect("tidy" in self.asked.reached).to(equal(True))

            with it("should reach what working every member out again reaches"):
                expect(self.asked.reached).to(equal(self.asked.fresh))

        with context("that takes away the decorator a class was joined with its framework's base by"):
            with before.all:
                self.asked = _AskedAfterRefresh("probes.py", _PROBES.replace("@agent_toolset\n", ""))

            with it("should no longer reach the member the framework called through that decorator"):
                expect("for_call" in self.asked.reached).to(equal(False))

            with it("should reach what working every member out again reaches"):
                expect(self.asked.reached).to(equal(self.asked.fresh))

    # A graph that read no folder belongs to no project, so it reads no config, whatever folder the process runs in.
    with context("of a graph that read no folder"):
        with it("should name no way, so the graph's code is reached only by calls and imports"):
            ways = CodeReach.of(Graph()).ways
            expect((ways.publishing_decorators, ways.registries, ways.scanned_bases)).to(equal((frozenset(), [], {})))

    with context("that its config does not name"):
        with before.all:
            self.operations, self.classes = _reached(_FILES)

        with it("should reach no operation, since the project reaches code only by calls and imports"):
            expect(self.operations).to(equal([]))

        with it("should reach no class"):
            expect(self.classes).to(equal([]))


# Card 055a899e26f5: the code files kept for a graph are one set whichever reader asks, CodeReach, the Clean Engineering
# code index or the TDD overlay, so a file's text is held once; a file a refresh names gone, or the old path of a renamed
# one, is dropped, and past its size the file asked for longest ago goes.
with description("the code files kept for a graph") as self:
    with before.each:

        self.folder = Path(SPEC_FOLDERS.made(prefix="kept-code-files-"))
        self.cart = self.folder / "shop" / "cart.py"
        self.cart.parent.mkdir()
        self.cart.write_text("class Cart:\n    pass\n", encoding="utf-8")

    with after.each:
        import shutil

        shutil.rmtree(self.folder, ignore_errors=True)

    with context("asked for by two readers of one graph"):
        with it("should be the same files"):
            graph = Graph()
            expect(KeptCodeFiles.of(graph) is KeptCodeFiles.of(graph)).to(equal(True))

    with context("with a file whose text changed since it was kept"):
        with it("should give the text it holds now"):
            kept = KeptCodeFiles()
            kept.file(self.cart)
            self.cart.write_text("class Cart:\n    def total(self) -> int:\n        return 1\n", encoding="utf-8")
            expect(kept.file(self.cart).text).to(equal("class Cart:\n    def total(self) -> int:\n        return 1\n"))

    with context("with a file a refresh names gone"):
        with it("should hold it no longer"):
            kept = KeptCodeFiles()
            kept.file(self.cart)
            self.cart.unlink()
            kept.forget_gone([self.cart])
            expect(self.cart in kept).to(equal(False))

    with context("with a file renamed, the refresh naming its old path and its new one"):
        with before.each:
            self.kept = KeptCodeFiles()
            self.kept.file(self.cart)
            self.renamed = self.cart.with_name("basket.py")
            self.cart.rename(self.renamed)
            self.kept.forget_gone([self.cart, self.renamed])

        with it("should hold the old path no longer"):
            expect(self.cart in self.kept).to(equal(False))

        with it("should give the text under the new path"):
            expect(self.kept.file(self.renamed).text).to(equal("class Cart:\n    pass\n"))

    with context("with a folder a refresh names gone"):
        with it("should hold none of the files it held"):
            kept = KeptCodeFiles()
            kept.file(self.cart)
            self.cart.unlink()
            self.cart.parent.rmdir()
            kept.forget_gone([self.cart.parent])
            expect(self.cart in kept).to(equal(False))

    with context("with more files asked for than it keeps"):
        with before.each:
            self.till = self.cart.with_name("till.py")
            self.till.write_text("class Till:\n    pass\n", encoding="utf-8")
            self.line = self.cart.with_name("line.py")
            self.line.write_text("class Line:\n    pass\n", encoding="utf-8")
            self.kept = KeptCodeFiles(size=2)
            for path in (self.cart, self.till, self.cart, self.line):
                self.kept.file(path)

        with it("should drop the file asked for longest ago"):
            expect([path in self.kept for path in (self.cart, self.till, self.line)]).to(equal([True, False, True]))


# Card 2f5349326f11: a check of the whole code asks whether each of tens of thousands of members is an entry point.
with description("the ways a project reaches code, asked of many members of one file"):
    with before.each:
        self.matched: list[str] = []
        original, matched = code_reach.fnmatch, self.matched

        def counting(file, pattern):
            matched.append(file)
            return original(file, pattern)

        code_reach.fnmatch = counting
        self.original = original
        ways = code_reach.WaysCodeIsReached({"entry_points": ["scripts/*.py:main", "tools/*.py:run"], "generated_adapters": ["gen/*.py"]})
        self.answers = [ways.is_entry_point("scripts/install.py", name) for name in ("main", "run", "other", "main")]
        self.generated = [ways.is_generated_adapter("scripts/install.py") for _ in range(3)]

    with after.each:
        code_reach.fnmatch = self.original

    with it("should answer which of them the file's entry points name"):
        expect(self.answers).to(equal([True, False, False, True]))

    with it("should match the file against each pattern once"):
        expect(len(self.matched)).to(equal(3))
