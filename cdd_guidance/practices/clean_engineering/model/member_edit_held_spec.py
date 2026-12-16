"""A member taken off or renamed on a class's card, written in a format that holds the outcome already: the code that
declares the class no longer writes the member, or writes it under its new name. The edit counts as written there, both
as it is first written after its answer and as ``graph.synch`` replays it, so no later change waits behind it (issue
#230: python could not write change 1920, the removal of choose_root from PracticeSessionOutput, whose code declared it
no longer, and every later Clean Engineering change waited). A rename whose old and new names the code both lacks is
written on the card alone, the code having nothing of it to write (card 1773026f777c), and a tool call naming a member
the class never held is still refused."""

import json
from pathlib import Path

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.change_log import NodeChange
from harness.graph.write_failures import FailedWrite, HandEdit, WriteFailuresTold
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[4]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering  # noqa: E402
from cdd_guidance.practices.clean_engineering.model.base_class_model import MemberNotOnClass  # noqa: E402
from cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model import MarkdownOoadClass  # noqa: E402
from cdd_guidance.practices.clean_engineering.model.python.python_class_model import PythonClass  # noqa: E402
from harness.mcp.mcp_server import ProjectToolsets  # noqa: E402
from space.session.spec_support.spec_folders import SPEC_FOLDERS  # noqa: E402
from space.session.spec_support.throwaway_project import ThrowawayProject  # noqa: E402

_TOOLSETS = (
    "cdd_guidance.practices.clean_engineering.model.base_class_model:OoadClass",
    "harness.graph.graph:Graph",
    "space.session.practices.practice_session_output:FidelitySessionOutput",
    "space.session.sessions:Sessions",
)
_SESSION_FILE = ".sessions/shop/session.json"
_MODEL = "shop/.context/shop-model.md"
_CODE = "shop/ledger.py"
_LEDGER = "shop/ledger"
_CARD = "# shop\n\n## Ledger\n\n------\n----\n+ record(entry: str): str\n+ close(): None\n"
# The code of the class, which declares record and no close, as code a person took close out of by hand.
_CODE_TEXT = "class Ledger:\n    def record(self, entry: str) -> str:\n        return entry\n"
# The same class inheriting from a base whose code already calls close by its new name, shut.
_INHERITING_CODE = "class Book:\n    def shut(self) -> None:\n        pass\n\n\n" + _CODE_TEXT.replace("class Ledger:", "class Ledger(Book):")


class _Told(WriteFailuresTold):
    """Who is told the graph's write failures, as a chat is: each kept to be read."""

    def __init__(self) -> None:
        self.told: list = []

    def failed(self, failure: FailedWrite) -> None:
        self.told.append(failure)

    def hand_edit(self, edit: HandEdit) -> None:
        self.told.append(edit)


class _Shop:
    """A throwaway project holding the class Ledger's card and the code that declares it, markdown chosen for the model
    and python for the code, whose class tools run as the cdd server answers a chat's call."""

    def __init__(self, card: str = _CARD, code: str = _CODE_TEXT, others: dict[str, str] | None = None) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        for file, text in {_SESSION_FILE: json.dumps({"name": "shop"}), "shop/.context/module-context.md": "# shop\n", _MODEL: card, _CODE: code, **(others or {})}.items():
            (self.root / file).parent.mkdir(parents=True, exist_ok=True)
            (self.root / file).write_text(text, encoding="utf-8")
        self.server = ProjectToolsets(project=self.root)
        self.server.start([ToolsetReference.parsed(text) for text in _TOOLSETS])
        self.server.invoke("sessions.switch", {"name": "shop", "create": True})
        for fidelity, format in (("model", "markdown"), ("code", "python")):
            self.server.invoke("fidelity-session-output.choose_format", {"session": _SESSION_FILE, "practice": "clean_engineering", "fidelity": fidelity, "format": format, "is_chosen": True})
        self.failures = _Told()
        self.graph.failures_told = self.failures

    @property
    def graph(self):
        return ToolCall({}, self.root).session.graph

    def edited(self, operation: str, member: str, file: str = _MODEL, **arguments: str) -> None:
        """Make operation's edit of member through the class's tool, named by file, its card or its code, as a chat
        calls it, and its writes after its answer."""
        named = {"member": f"{_LEDGER}/{member}"} if member and "member" in operation else {}
        call = ToolCall({"file": file, "read_path": _LEDGER, **named, **arguments}, self.root, ToolRequest(tool=f"ooad-class.{operation}", answers_a_chat=True))
        with CALLS_BEING_ANSWERED.answering(call):
            self.server.answer(f"ooad-class.{operation}", call)
        WRITES_AFTER_ANSWER.of(self.graph.changes).write_waiting()

    def replayed(self, operation: str, member: str, file: str = _MODEL, **arguments: str) -> None:
        """Keep operation's edit of member, or of the class when none, in the Change Log with no format having written
        it, then synch the graph."""
        node_class = PythonClass if file == _CODE else MarkdownOoadClass
        kind = f"{node_class.__module__}.{node_class.__qualname__}"
        said = {**({"member": f"{_LEDGER}/{member}"} if member else {}), **arguments}
        self.graph.changes.append(NodeChange(kind, _LEDGER, file, operation, said, node_name="Ledger", practice="clean_engineering", named_before={"member": member} if member else {}))
        self.graph.synch(ToolCall({}, self.root))

    def waiting(self) -> list[tuple[str, str]]:
        """Each change waiting for a format of the class, as that format and the change's operation."""
        changes = self.graph.changes
        return [(each.format, change.operation) for each in self.graph.active_fidelity_formats if each.practice == "clean_engineering" for change in changes.waiting_for(each)]

    def text(self, file: str) -> str:
        return (self.root / file).read_text(encoding="utf-8")

    def members(self) -> list[str]:
        """The name of each member the graph holds on the class."""
        nodes = self.graph.practices.opened["clean_engineering"].reading.in_graph
        return sorted(edge.child.name for oclass in nodes.nodes_at_path(_LEDGER) for edge in nodes.edge_index.leaving(oclass) if edge.child.type in ("Property", "Operation"))


def _refusal(made) -> Exception | None:
    try:
        made()
    except Exception as refused:  # noqa: BLE001 - whatever refused the call is what the example reads
        return refused
    return None


with description("a member edit on a class's card, its code already as the edit leaves it") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()

    with context("that takes off a member the code no longer declares"):
        with before.all:
            self.shop = _Shop()
            self.refusal = _refusal(lambda: self.shop.edited("remove_member", "close"))

        with it("should raise nothing"):
            expect(self.refusal).to(equal(None))

        with it("should leave no change waiting for a format"):
            expect(self.shop.waiting()).to(be_empty)

        with it("should tell no failed write"):
            expect(self.shop.failures.told).to(be_empty)

        with it("should leave the code as it was"):
            expect(self.shop.text(_CODE)).to(equal(_CODE_TEXT))

        with it("should hold the class without the member"):
            expect(self.shop.members()).to(equal(["record"]))

    with context("that renames a member the code already declares by its new name"):
        with before.all:
            self.shop = _Shop(code=_CODE_TEXT + "\n    def shut(self) -> None:\n        pass\n")
            self.before = self.shop.text(_CODE)
            self.refusal = _refusal(lambda: self.shop.edited("rename_member", "close", name="shut"))

        with it("should leave no change waiting for a format"):
            expect((self.refusal, self.shop.waiting())).to(equal((None, [])))

        with it("should leave the code as it was"):
            expect(self.shop.text(_CODE)).to(equal(self.before))

        with it("should hold the member once, by its new name"):
            expect(self.shop.members()).to(equal(["record", "shut"]))

    # Card 1773026f777c: a member only the card declares has nothing in the code to rename, so the rename is written on
    # the card alone; it was told as a failed write, or refused when written in the call.
    with context("that renames a member the code declares by neither name"):
        with before.all:
            self.shop = _Shop()
            self.refusal = _refusal(lambda: self.shop.edited("rename_member", "close", name="shut"))

        with it("should rename it on the card"):
            expect((self.refusal, self.shop.text(_MODEL))).to(equal((None, _CARD.replace("close", "shut"))))

        with it("should leave the code as it was"):
            expect(self.shop.text(_CODE)).to(equal(_CODE_TEXT))

        with it("should leave no change waiting for a format"):
            expect(self.shop.waiting()).to(be_empty)

        with it("should tell no failed write"):
            expect(self.shop.failures.told).to(be_empty)

    # Issue #255: ooad-class.rename_member of story-keys on Screen, which inherits it from ServesStories, whose code had
    # renamed it already: "MemberNotOnClass: Screen holds no property or operation at 'practices/ux/model/screen/story-keys'".
    with context("that renames a member the class inherits, which the code already writes by its new name in the base"):
        with before.all:
            self.shop = _Shop(card=_CARD.replace("## Ledger", "## Ledger : Book"), code=_INHERITING_CODE)
            self.refusal = _refusal(lambda: self.shop.edited("rename_member", "close", name="shut"))

        with it("should rename it on the card"):
            expect((self.refusal, self.shop.text(_MODEL))).to(equal((None, _CARD.replace("## Ledger", "## Ledger : Book").replace("close", "shut"))))

        with it("should leave no change waiting for a format, and tell no failed write"):
            expect((self.shop.waiting(), self.shop.failures.told, self.shop.text(_CODE))).to(equal(([], [], _INHERITING_CODE)))

    with context("that renames, through the code, a private member the card never wrote"):
        # Change 2101: Graph._synched_all renamed to synched_in_turn in the code, a member no card of Graph lists.
        with before.all:
            self.shop = _Shop(code=_CODE_TEXT + "\n    def _tally(self) -> None:\n        pass\n")
            self.refusal = _refusal(lambda: self.shop.edited("rename_member", "tally", file=_CODE, name="count"))

        with it("should rename it in the code"):
            expect((self.refusal, "def count" in self.shop.text(_CODE))).to(equal((None, True)))

        with it("should leave the card as it was"):
            expect(self.shop.text(_MODEL)).to(equal(_CARD))

        with it("should leave no change waiting for a format"):
            expect(self.shop.waiting()).to(be_empty)

        with it("should tell no failed write"):
            expect(self.shop.failures.told).to(be_empty)

    # Card 9e5b5dbe06a5: Graph.formats_chosen was added by ooad-class.new_member, its code then taken out by hand and
    # saved, and the removal from the card was refused.
    with context("that takes off a member the tool added, whose code a person then saved without it"):
        with before.all:
            self.shop = _Shop()
            self.shop.edited("new_member", "", declaration="audit(): None")
            self.added = "def audit" in self.shop.text(_CODE)
            (self.shop.root / _CODE).write_text(_CODE_TEXT, encoding="utf-8")
            self.refusal = _refusal(lambda: self.shop.edited("remove_member", "audit"))

        with it("should raise nothing"):
            expect((self.added, self.refusal)).to(equal((True, None)))

        with it("should take it off the card"):
            expect(self.shop.text(_MODEL)).to(equal(_CARD))

        with it("should keep the code as the person saved it"):
            expect(self.shop.text(_CODE)).to(equal(_CODE_TEXT))

        with it("should hold the class without the member"):
            expect(self.shop.members()).to(equal(["close", "record"]))

        with it("should leave no change waiting for a format"):
            expect(self.shop.waiting()).to(be_empty)

    with context("that names a member the class never held"):
        with before.all:
            self.shop = _Shop()
            self.refusal = _refusal(lambda: self.shop.edited("remove_member", "undo"))

        with it("should refuse the call"):
            expect(type(self.refusal)).to(equal(MemberNotOnClass))

        with it("should keep no change in the log"):
            expect(self.shop.graph.changes.last_position).to(equal(0))

    # Issue #255: rename_member and remove_member refused `story_keys` for the path `story-keys`, without saying why.
    with context("that names a member by its path spelled as the code writes its name"):
        with before.all:
            self.shop = _Shop(card=_CARD.replace("close", "last_entry"))
            self.refusal = _refusal(lambda: self.shop.edited("remove_member", "last_entry"))

        with it("should make the edit on the member at that path"):
            expect((self.refusal, self.shop.text(_MODEL))).to(equal((None, _CARD.replace("+ close(): None\n", ""))))

        with it("should keep the change at the path the graph holds the member by"):
            expect([change.arguments.get("member") for change in self.shop.graph.changes.after(0)]).to(equal([f"{_LEDGER}/last-entry"]))

    # Card 60652a0c2601: the other member a move names is found in either spelling, as the member it moves is.
    with context("that moves a member before another named by its path spelled as the code writes its name"):
        with before.all:
            card = "# shop\n\n## Ledger\n\n------\n----\n+ last_entry(): None\n+ record(entry: str): str\n"
            code = "class Ledger:\n    def last_entry(self) -> None:\n        pass\n\n    def record(self, entry: str) -> str:\n        return entry\n"
            self.shop = _Shop(card=card, code=code)
            self.refusal = _refusal(lambda: self.shop.edited("move_member_before", "record", other=f"{_LEDGER}/last_entry"))
            self.moved = card.replace("+ last_entry(): None\n+ record(entry: str): str\n", "+ record(entry: str): str\n+ last_entry(): None\n")

        with it("should move it before the other on the card"):
            expect((self.refusal, self.shop.text(_MODEL))).to(equal((None, self.moved)))

        with it("should keep the change naming the other at the path the graph holds it by"):
            expect([change.arguments.get("other") for change in self.shop.graph.changes.after(0)]).to(equal([f"{_LEDGER}/last-entry"]))

    # Card 60652a0c2601: a path's last part spelled with an underscore is the member's code name, never another member
    # whose name only differs by a leading underscore.
    with context("whose class holds a member and a private member of the same words"):
        with before.all:
            card = "# shop\n\n## Ledger\n\n------\n----\n+ close(): None\n- _close(): None\n"
            code = "class Ledger:\n    def close(self) -> None:\n        pass\n\n    def _close(self) -> None:\n        pass\n"
            self.shop = _Shop(card=card, code=code)
            self.refusal = _refusal(lambda: self.shop.edited("remove_member", "_close"))

        with it("should take off the private member"):
            expect((self.refusal, self.shop.members())).to(equal((None, ["close"])))

        with it("should keep the change naming the private member as the call wrote it, since both are at one path"):
            expect([change.arguments.get("member") for change in self.shop.graph.changes.after(0)]).to(equal([f"{_LEDGER}/_close"]))

    with context("whose class holds a member and a private member of the same words, the public one named"):
        with before.all:
            card = "# shop\n\n## Ledger\n\n------\n----\n- _close(): None\n+ close(): None\n"
            code = "class Ledger:\n    def _close(self) -> None:\n        pass\n\n    def close(self) -> None:\n        pass\n"
            self.shop = _Shop(card=card, code=code)
            self.refusal = _refusal(lambda: self.shop.edited("remove_member", "close"))

        with it("should take off the public member, whichever the class writes first"):
            expect((self.refusal, self.shop.members())).to(equal((None, ["_close"])))

    # Card 9e5b5dbe06a5: member="formats_chosen", the member's name where its path was asked for, was refused naming only
    # what was given, so the robot could not tell what to pass and wrote the card by hand.
    with context("that names a member by its name, not its path"):
        with before.all:
            self.shop = _Shop()
            call = ToolCall({"file": _MODEL, "read_path": _LEDGER, "member": "close"}, self.shop.root, ToolRequest(tool="ooad-class.remove_member", answers_a_chat=True))
            with CALLS_BEING_ANSWERED.answering(call):
                self.refusal = _refusal(lambda: self.shop.server.answer("ooad-class.remove_member", call))

        with it("should refuse the call, naming the path of each member the class holds"):
            expect(str(self.refusal)).to(contain(f"{_LEDGER}/close", f"{_LEDGER}/record"))

    with context("that names a member by its name as the code writes it, not its path"):
        with before.all:
            self.shop = _Shop(card=_CARD.replace("close", "last_entry"))
            call = ToolCall({"file": _MODEL, "read_path": _LEDGER, "member": "last_entry"}, self.shop.root, ToolRequest(tool="ooad-class.remove_member", answers_a_chat=True))
            with CALLS_BEING_ANSWERED.answering(call):
                self.refusal = _refusal(lambda: self.shop.server.answer("ooad-class.remove_member", call))

        with it("should refuse the call"):
            expect(type(self.refusal)).to(equal(MemberNotOnClass))


with description("a member edit replayed from the Change Log") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()

    with context("that took off a member neither the card nor the code writes now"):
        with before.all:
            self.shop = _Shop(card=_CARD.replace("+ close(): None\n", ""))
            self.shop.replayed("remove_member", "close")

        with it("should leave no change waiting for a format"):
            expect(self.shop.waiting()).to(be_empty)

        with it("should tell no failed write"):
            expect(self.shop.failures.told).to(be_empty)

    with context("that took off a member the card no longer writes and the code still declares"):
        with before.all:
            self.shop = _Shop(card=_CARD.replace("+ record(entry: str): str\n", ""), code=_CODE_TEXT + "\n    def close(self) -> None:\n        pass\n")
            self.shop.replayed("remove_member", "record")

        with it("should take the member out of the code"):
            expect(self.shop.text(_CODE)).not_to(contain("def record"))

        with it("should leave no change waiting for a format"):
            expect(self.shop.waiting()).to(be_empty)

    with context("that renamed a member the card and the code both write by its new name"):
        with before.all:
            self.shop = _Shop(card=_CARD.replace("close", "shut"), code=_CODE_TEXT + "\n    def shut(self) -> None:\n        pass\n")
            self.shop.replayed("rename_member", "close", name="shut")

        with it("should leave no change waiting for a format"):
            expect(self.shop.waiting()).to(be_empty)

    with context("that added a member the card and the code both declare"):
        with before.all:
            self.shop = _Shop()
            self.shop.replayed("new_member", "", declaration="record(entry: str): str")

        with it("should leave no change waiting for a format"):
            expect(self.shop.waiting()).to(be_empty)

        with it("should tell no failed write"):
            expect(self.shop.failures.told).to(be_empty)

        with it("should leave the code as it was"):
            expect(self.shop.text(_CODE)).to(equal(_CODE_TEXT))

    with context("that moved the class to a file that declares it now"):
        with before.all:
            self.shop = _Shop()
            (self.shop.root / _CODE).rename(self.shop.root / "shop/books.py")
            self.shop.graph.synch(ToolCall({}, self.shop.root))
            self.shop.replayed("move_to", "", file=_CODE, to="shop/books.py")

        with it("should leave no change waiting for a format, and the file as it was"):
            expect((self.shop.waiting(), self.shop.failures.told, self.shop.text("shop/books.py"))).to(equal(([], [], _CODE_TEXT)))

# A file that imports the class and calls it, one that only passes everything on, and one that calls it naming neither.
_USING = {
    "desk/__init__.py": "from shop.ledger import *\n",
    "desk/clerk.py": "from desk import Ledger\n\n\nclass Clerk:\n    def __init__(self, ledger: Ledger) -> None:\n        self.ledger = ledger\n\n    def sell(self) -> str:\n        return self.ledger.record(\"a pen\")\n",
    "desk/manager.py": "from desk.clerk import Clerk\n\n\nclass Manager:\n    def __init__(self, clerk: Clerk) -> None:\n        self.clerk = clerk\n\n    def sell(self) -> str:\n        return self.clerk.ledger.record(\"a book\")\n",
}


with description("an edit of a class used by files no call has had the graph read yet") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()
        self.using = list(_USING)

    with after.all:
        self.made_describe.remove()

    with context("that renames a member"):
        with before.all:
            self.shop = _Shop(others=_USING)
            self.shop.edited("rename_member", "record", file=_CODE, name="enter")

        with it("should rename each call of it, in a file that names the class and in one that does not"):
            expect([self.shop.text(file) for file in self.using]).to(equal([_USING[file].replace(".record(", ".enter(") for file in self.using]))

    with context("that renames the class"):
        with before.all:
            self.shop = _Shop(others=_USING)
            self.shop.edited("rename", "", file=_CODE, name="Journal")

        with it("should rename it in each file that imports it, through another too"):
            expect([self.shop.text(file) for file in self.using]).to(equal([_USING[file].replace("import Ledger", "import Journal").replace(": Ledger", ": Journal") for file in self.using]))

    with context("that moves the class to another file"):
        with before.all:
            self.shop = _Shop(others=_USING)
            self.shop.edited("move_to", "", file=_CODE, to="shop/books.py")

        with it("should import it from there"):
            expect(self.shop.text("desk/__init__.py")).to(equal("from shop.ledger import *\nfrom shop.books import Ledger\n"))

    with context("that declares a member again, whose code holds a comment the declaration cannot write back"):
        with before.all:
            code = "class Ledger:\n    def record(self, entry: dict[\n        str,  # its account\n        int,\n    ]) -> str:\n        return entry\n"
            self.shop = _Shop(code=code)
            self.texts = {file: self.shop.text(file) for file in (_MODEL, _CODE)}
            self.refusal = _refusal(lambda: self.shop.edited("edit_member", "record", declaration="record(entry: Entry): str"))

        with it("should be refused, naming the line of the code"):
            expect(str(self.refusal)).to(contain("line 3 of its class's code holds `# its account`"))

        with it("should leave the card and the code as they were, and no change waiting"):
            expect(({file: self.shop.text(file) for file in self.texts}, self.shop.waiting())).to(equal((self.texts, [])))


def _held(lines: list[str], operation: str, member: str, **arguments: str) -> bool:
    """Whether the Python declaration lines already writes the class as operation's edit of member leaves it."""
    adapter = CleanEngineering().formats.adapter_class("python")
    oclass = adapter().class_type("Ledger", 1)
    return oclass.span_holds_edit(oclass.span_read(lines, adapter), operation, {"named_before": {"member": member}, **arguments})


with description("whether a class's declaration holds a member edit already"):
    with it("should not count a field only the constructor assigns as taken off"):
        expect(_held(["class Ledger:", "    def __init__(self, balance: int) -> None:", "        self.balance = balance"], "remove_member", "balance")).to(equal(False))

    with it("should not count the constructor a card calls by the class's name as taken off"):
        expect(_held(["class Ledger:", "    def __init__(self) -> None:", "        pass"], "remove_member", "Ledger")).to(equal(False))

    with it("should not count a member the declaration spells otherwise as taken off"):
        expect(_held(["class Ledger:", "    def lastEntry(self) -> None:", "        pass"], "remove_member", "last_entry")).to(equal(False))

    with it("should not count a rename as written while the declaration still writes the old name"):
        expect(_held(["class Ledger:", "    def close(self) -> None:", "        pass", "    def shut(self) -> None:", "        pass"], "rename_member", "close", name="shut")).to(equal(False))
