"""ShopOfTwoModules. The small project the specs of the Change Log share: two modules with a class model each, edited
through the published class tools of a server started in this process, on a project of its own."""

import json

from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import ToolCall
from harness.graph.explorer import FormatsSynched
from harness.graph.persistent_node import CALLS_BEING_ANSWERED
from harness.mcp.mcp_server import ProjectToolsets
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.throwaway_project import SERVED_SESSIONS, ThrowawayProject

CART_CARD, CART_CODE = "cart/.context/cart-model.md", "cart/cart.py"
TILL_CARD, TILL_CODE = "till/.context/till-model.md", "till/till.py"
CART, VOUCHER, TILL = "cart/cart", "cart/voucher", "till/till"
CARD = "# {module}\n\n## {name}\n\nOne {module} of the shop.\n\n------\n----\n+ show(): str\n"
CODE = "class {name}:\n    def show(self) -> str:\n        return ''\n"
FILES = {
    "cart/.context/module-context.md": "# cart\n",
    "till/.context/module-context.md": "# till\n",
    CART_CARD: CARD.format(module="cart", name="Cart") + "\n## Voucher\n\nA voucher of the shop.\n\n------\n----\n+ show(): str\n",
    TILL_CARD: CARD.format(module="till", name="Till"),
    CART_CODE: CODE.format(name="Cart"),
    TILL_CODE: CODE.format(name="Till"),
}
_TOOLSETS = ("cdd_guidance.practices.clean_engineering.model.base_class_model:OoadClass", "space.session.sessions:Sessions", "harness.graph.graph:Graph")


class ShopOfTwoModules:
    """A throwaway shop of two modules, each with its model markdown and its code, whose class tools write both, and each
    other of formats the model is drawn in; files are written over those it starts with."""

    def __init__(self, files: dict[str, str] | None = None, formats: tuple[str, ...] = ("markdown", "python")) -> None:
        self._project = ThrowawayProject()
        self.root = self._project.root
        (self.root / ".git").mkdir()
        practices = {"clean_engineering": {"enabled": True, "fidelities": {"model": {"formats": list(formats)}}}}
        session = json.dumps({"name": "main", "workpath": str(self.root), "practices": practices})
        for file, text in {**FILES, **(files or {}), ".sessions/main/session.json": session}.items():
            (self.root / file).parent.mkdir(parents=True, exist_ok=True)
            (self.root / file).write_text(text, encoding="utf-8")
        self._server_started()

    def _server_started(self) -> None:
        self._server = ProjectToolsets(project=self.root)
        self._server.start([ToolsetReference.parsed(text) for text in _TOOLSETS])
        ToolCall({}, self.root).session.session_graph.current_of("clean_engineering", [self.root / CART_CARD, self.root / TILL_CARD])

    def server_started_again(self) -> None:
        SERVED_SESSIONS.forget_under(self.root)
        self._server_started()

    def call(self, tool: str, **arguments):
        return self._server.invoke(tool, arguments)

    def synched(self) -> FormatsSynched:
        """graph.synch called as the cdd server calls it, while the call is being answered; its answer."""
        with CALLS_BEING_ANSWERED.answering(ToolCall({}, self.root)):
            return self.call("graph.synch")

    def new_member(self, file: str, path: str, declaration: str) -> None:
        self.call("ooad-class.new_member", file=file, read_path=path, declaration=declaration)

    def by_hand(self, file: str, old: str, new: str) -> None:
        (self.root / file).write_text(self.text(file).replace(old, new, 1), encoding="utf-8")

    def text(self, file: str) -> str:
        return (self.root / file).read_text(encoding="utf-8")

    @property
    def graph(self):
        return ToolCall({}, self.root).session.session_graph.graph

    def waiting(self, format: str) -> list[str]:
        """The path of the class of each change still waiting for format."""
        changes = self.graph.changes
        return [change.node_path for each in self.graph.active_fidelity_formats if each.format == format for change in changes.waiting_for(each)]

    def failure_told(self, format: str) -> str:
        return self.graph.changes.failure_of(format)

    def removed(self) -> None:
        self._project.close()
