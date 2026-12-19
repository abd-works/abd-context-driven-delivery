"""A shop project for calling every node tool of a UX map from a chat, every format the session offers active, and
what each call did: each tool with the arguments it is called with on the shop's map, a project of its own for each
call, and the call's failures, the changes left waiting and its time (*ToolRun*). The map's drawing is seeded only when
asked, since each drawing written runs the drawio_ux command line in Node."""

from __future__ import annotations

import json
import time
from functools import cache
from pathlib import Path

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.ux.model.drawio.nodes import DrawioUxMap
from cdd_guidance.practices.ux.model.graph_slice import UxGraphSlice
from cdd_guidance.practices.ux.model.html.nodes import HtmlUxMap
from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap
from cdd_guidance.practices.ux.model.whiteboard.nodes import WhiteboardUxMap
from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.graph import Graph
from harness.graph.persistent_node import OwnLinesNotWritten
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER
from harness.installation.data_class import data_of
from harness.mcp.mcp_server import ProjectToolsets
from space.session.spec_support.throwaway_project import ThrowawayProject
from space.session.spec_support.spec_folders import SPEC_FOLDERS

TOOLSETS = (
    "cdd_guidance.practices.ux.model.ux_map:UxMap",
    "cdd_guidance.practices.ux.model.nodes:Screen",
    "cdd_guidance.practices.ux.model.nodes:Region",
    "cdd_guidance.practices.ux.model.nodes:Control",
    "cdd_guidance.practices.ux.model.nodes:Interaction",
    "cdd_guidance.practices.ux.model.nodes:Transition",
    "cdd_guidance.practices.ux.model.nodes:ContentType",
    "cdd_guidance.practices.ux.model.nodes:NavComponent",
    "cdd_guidance.practices.ux.model.nodes:UxContext",
    "space.session.sessions:Sessions",
    "harness.graph.graph:Graph",
)
# Every format a session offers the UX practice's fidelities beside the map's own JSON document.
FORMATS = ["drawio", "claude_artifact", "markdown", "html"]
MAP_FILE = "ux/ux.json"
BROWSE = "sell-books/browse-books/browse-book-list"
SCENARIO = f"{BROWSE}/pick-a-book"
SCENARIO_LINK = f"[Browse Book List › Pick a book](#{SCENARIO})"
SORT_LINK = f"[Browse Book List › Sort the books](#{BROWSE}/sort-the-books)"


def _step(place: str, words: str) -> str:
    return f"[Browse Book List › Pick a book › {words}](#{SCENARIO}/{place})"


OPENS = _step("step-2", "the Customer opens the book list")
LISTED = _step("step-3", "every book is listed")
SORTED = _step("step-3/step-1", "the books are sorted by title")
PICKS = _step("step-4", "the Customer picks Dune")
SHOWN = _step("step-5", "Dune is shown")
FILES = {
    ".context/story-map.md": "# (E) Sell Books\n## (E) Browse Books\n### (S) Customer --> Browse Book List\n",
    "story_tests/sell-books/browse-books/browse_books_story.test.md": (
        "# Sub-epic: Browse Books\n\n## Story: Browse Book List\n\n#### Scenario: Pick a book\n\n"
        "*Given* a Customer\n*When* the Customer opens the book list\n*Then* every book is listed\n"
        "  *And* the books are sorted by title\n*When* the Customer picks Dune\n*Then* Dune is shown\n"
        "\n#### Scenario: Sort the books\n\n*Given* a Customer\n*When* the Customer sorts by title\n*Then* the books are sorted\n"
    ),
    MAP_FILE: JsonUxMap().parse(json.dumps({"name": "Shop", "context": {"notes": ["Cart opens from every screen"], "invariants": ["Tabs share chrome"]}, "screens": [
        {
            "name": "Book List", "shows": [f"[Browse Book List](#{BROWSE})"], "shows_scenarios": [SCENARIO_LINK],
            "step_keys": [OPENS], "state": {"page": "home"},
            "interactions": [{"name": "the Customer opens the list", "pair": {"when": OPENS, "thens": [LISTED, SORTED]}, "state": {"page": "list"}}],
            "regions": [
                {"name": "Books", "controls": [
                    {"name": "Open", "control_type": "button", "shows_scenarios": [SCENARIO_LINK], "step_keys": [PICKS], "interactions": [{"name": "the Customer picks Dune", "pair": {"when": PICKS, "thens": [SHOWN]}, "state": {"page": "book"}}, {"name": "the Customer goes back", "destination": {"path": "book-list"}}]},
                    {"name": "Sort", "control_type": "button"},
                ]},
                {"name": "Filters"},
            ],
        },
        {"name": "Book Details", "state": {"page": "book"}},
    ], "transitions": [
        {"name": "Refresh List", "from_screen": {"path": "book-list"}, "to_screen": {"path": "book-list"}, "trigger": "refresh", "nav_type": "action"},
        {"name": "Sort List", "from_screen": {"path": "book-list"}, "to_screen": {"path": "book-list"}, "trigger": "sort", "nav_type": "action"},
    ], "content_types": [
        {"name": "Book", "hierarchy": "Shop > Book", "key_actions": ["open"]},
        {"name": "Review", "hierarchy": "Book > Review", "key_actions": ["write"]},
    ], "nav_components": [
        {"name": "Top Nav", "ux_type": "top nav", "destinations": [{"path": "book-list"}, {"path": "book-details"}]},
        {"name": "Footer", "ux_type": "footer", "destinations": [{"path": "book-list"}]},
    ]})).save(),
}
_SHOP_MAP = JsonUxMap().parse(FILES[MAP_FILE])
# The board and the mockup's page beside the map, each drawn or written from it.
BESIDE = {"ux/ux.whiteboard": WhiteboardUxMap().render(_SHOP_MAP), "ux/shop.html": HtmlUxMap().copy_of(_SHOP_MAP).save()}
DRAWING_FILE = "ux/ux.drawio"
LIST = "shop/book-list"
DETAILS = "shop/book-details"
BOOKS = f"{LIST}/books"
OPEN = f"{BOOKS}/open"
REFRESH, SORTING = "shop/refresh-list", "shop/sort-list"
BOOK, REVIEW = "shop/book", "shop/review"
TOP_NAV, FOOTER = "shop/top-nav", "shop/footer"
CONTEXT = "shop/context"
PICKED, BACK, OPENED = f"{OPEN}/the-customer-picks-dune", f"{OPEN}/the-customer-goes-back", f"{LIST}/the-customer-opens-the-list"


def at(path: str) -> dict:
    return {"file": MAP_FILE, "read_path": path}


# Each node tool of a UX map, with the arguments it is called with on the map above.
CALLS = (
    ("ux-map.new_screen", {**at("shop"), "name": "Checkout"}),
    ("ux-map.rename", {**at("shop"), "name": "Bookshop"}),
    ("ux-map.edit_field", {**at("shop"), "field": "theme_tokens", "text": "brand.css"}),
    ("ux-map.edit_field", {**at("shop"), "field": "production_views", "text": '{"BooksView": "src/books/BooksView.tsx"}'}),
    ("ux-map.edit_field", {**at("shop"), "field": "prototype_screen", "text": '{"component": "Shop", "file": "shop/Shop.dc.html"}'}),
    ("screen.rename", {**at(LIST), "name": "Book Shelf"}),
    ("screen.edit_description", {**at(LIST), "description": "Every book the shop sells."}),
    ("screen.edit_field", {**at(LIST), "field": "layout", "text": "grid"}),
    ("screen.edit_field", {**at(LIST), "field": "state", "text": '{"page": "shelf"}'}),
    ("screen.new_region", {**at(LIST), "name": "Basket"}),
    ("screen.new_interaction", {**at(LIST), "name": "the Customer picks a book", "when": PICKS, "thens": [SHOWN]}),
    ("screen.set_interaction_pair", {**at(LIST), "interaction": "the Customer opens the list", "when": OPENS, "thens": [LISTED, SORTED], "state": {"page": "sorted"}}),
    ("screen.set_interaction_example_states", {**at(LIST), "interaction": "the Customer opens the list", "example_states": {"row-1": {"page": "sorted"}}}),
    ("screen.remove_interaction", {**at(LIST), "interaction": "the Customer opens the list"}),
    ("screen.link", {**at(DETAILS), "relation": "shows_scenarios", "target": f"{BROWSE}/sort-the-books"}),
    ("screen.move_shown_to", {**at(LIST), "other": at(DETAILS), "shown": [SCENARIO_LINK]}),
    ("screen.unlink", {**at(LIST), "relation": "shows_scenarios", "target": SCENARIO}),
    ("screen.relink", {**at(LIST), "relation": "shows_scenarios", "old": SCENARIO, "new": f"{BROWSE}/sort-the-books"}),
    ("screen.remove_steps_served_alone", {**at(LIST), "field": "step_keys"}),
    ("screen.remove_step_served_alone", {**at(LIST), "step": OPENS}),
    ("screen.relink_step_served_alone", {**at(LIST), "step": OPENS, "to": LISTED}),
    ("screen.move_before", {**at(DETAILS), "other": at(LIST)}),
    ("screen.move_after", {**at(LIST), "other": at(DETAILS)}),
    ("screen.remove", at(DETAILS)),
    ("region.rename", {**at(BOOKS), "name": "Shelf"}),
    ("region.edit_field", {**at(BOOKS), "field": "area", "text": "main"}),
    ("region.edit_field", {**at(BOOKS), "field": "view", "text": "views/BooksView.dc.html"}),
    ("region.new_control", {**at(BOOKS), "name": "Search", "control_type": "input"}),
    ("region.move_before", {**at(f"{LIST}/filters"), "other": at(BOOKS)}),
    ("region.move_after", {**at(BOOKS), "other": at(f"{LIST}/filters")}),
    ("region.remove", at(f"{LIST}/filters")),
    ("region.move_under", {**at(f"{LIST}/filters"), "parent": DETAILS}),
    ("control.rename", {**at(OPEN), "name": "View"}),
    ("control.edit_field", {**at(OPEN), "field": "label", "text": "Open the book"}),
    ("control.move_before", {**at(f"{BOOKS}/sort"), "other": at(OPEN)}),
    ("control.move_after", {**at(OPEN), "other": at(f"{BOOKS}/sort")}),
    ("control.remove", at(f"{BOOKS}/sort")),
    ("control.move_under", {**at(f"{BOOKS}/sort"), "parent": f"{LIST}/filters"}),
    ("control.link", {**at(f"{BOOKS}/sort"), "relation": "shows_scenarios", "target": f"{BROWSE}/sort-the-books"}),
    ("control.new_interaction", {**at(f"{BOOKS}/sort"), "name": "the Customer picks from the sorted list", "when": PICKS, "thens": [SHOWN]}),
    ("control.set_interaction_pair", {**at(OPEN), "interaction": "the Customer picks Dune", "when": PICKS, "thens": [SHOWN], "state": {"page": "details"}}),
    ("control.set_interaction_example_states", {**at(OPEN), "interaction": "the Customer picks Dune", "example_states": {"row-1": {"page": "dune"}}}),
    ("control.remove_interaction", {**at(OPEN), "interaction": "the Customer picks Dune"}),
    ("control.unlink", {**at(OPEN), "relation": "shows_scenarios", "target": SCENARIO}),
    ("control.relink", {**at(OPEN), "relation": "shows_scenarios", "old": SCENARIO, "new": f"{BROWSE}/sort-the-books"}),
    ("control.remove_steps_served_alone", {**at(OPEN), "field": "step_keys"}),
    ("control.remove_step_served_alone", {**at(OPEN), "step": PICKS}),
    ("control.relink_step_served_alone", {**at(OPEN), "step": PICKS, "to": SHOWN}),
    ("interaction.rename", {**at(PICKED), "name": "pick Dune"}),
    ("interaction.edit_field", {**at(PICKED), "field": "effect", "text": "the book opens"}),
    ("interaction.link", {**at(OPENED), "relation": "destination", "target": DETAILS}),
    ("interaction.unlink", {**at(BACK), "relation": "destination", "target": LIST}),
    ("interaction.relink", {**at(BACK), "relation": "destination", "old": LIST, "new": DETAILS}),
    ("interaction.move_under", {**at(PICKED), "parent": f"{BOOKS}/sort"}),
    ("interaction.move_before", {**at(BACK), "other": at(PICKED)}),
    ("interaction.move_after", {**at(PICKED), "other": at(BACK)}),
    ("interaction.remove", at(OPENED)),
    ("ux-map.new_transition", {**at("shop"), "name": "Open Details", "trigger": "open", "nav_type": "action",
                                "from_screen": LIST, "to_screen": DETAILS}),
    ("transition.rename", {**at(REFRESH), "name": "Reload List"}),
    ("transition.edit_field", {**at(REFRESH), "field": "trigger", "text": "reload"}),
    ("transition.edit_field", {**at(REFRESH), "field": "nav_type", "text": "tab"}),
    ("transition.link", {**at(REFRESH), "relation": "to_screen", "target": DETAILS}),
    ("transition.unlink", {**at(REFRESH), "relation": "to_screen", "target": LIST}),
    ("transition.relink", {**at(REFRESH), "relation": "from_screen", "old": LIST, "new": DETAILS}),
    ("transition.move_before", {**at(SORTING), "other": at(REFRESH)}),
    ("transition.move_after", {**at(REFRESH), "other": at(SORTING)}),
    ("transition.remove", at(SORTING)),
    ("ux-map.new_content_type", {**at("shop"), "name": "Author", "hierarchy": "Book > Author"}),
    ("content-type.rename", {**at(REVIEW), "name": "Book Review"}),
    ("content-type.edit_field", {**at(BOOK), "field": "hierarchy", "text": "Catalogue > Book"}),
    ("content-type.edit_field", {**at(BOOK), "field": "key_actions", "text": '["open", "buy"]'}),
    ("content-type.move_before", {**at(REVIEW), "other": at(BOOK)}),
    ("content-type.move_after", {**at(BOOK), "other": at(REVIEW)}),
    ("content-type.remove", at(BOOK)),
    ("ux-map.new_nav_component", {**at("shop"), "name": "Side Bar", "ux_type": "side nav"}),
    ("nav-component.rename", {**at(FOOTER), "name": "Page Footer"}),
    ("nav-component.edit_field", {**at(TOP_NAV), "field": "ux_type", "text": "tabs"}),
    ("nav-component.unlink", {**at(TOP_NAV), "relation": "destinations", "target": DETAILS}),
    ("nav-component.relink", {**at(TOP_NAV), "relation": "destinations", "old": LIST, "new": DETAILS}),
    ("nav-component.link", {**at(FOOTER), "relation": "destinations", "target": DETAILS}),
    ("nav-component.move_before", {**at(FOOTER), "other": at(TOP_NAV)}),
    ("nav-component.move_after", {**at(TOP_NAV), "other": at(FOOTER)}),
    ("nav-component.remove", at(FOOTER)),
    ("ux-context.edit_field", {**at(CONTEXT), "field": "notes", "text": '["Search is on every page"]'}),
    ("ux-context.remove", at(CONTEXT)),
    ("ux-context.rename", {**at(CONTEXT), "name": "Shop Notes"}),
    ("ux-map.relink_stale_step", {**at("shop"), "place": "step-2"}),
)
# The tool that relinks a stale step link needs a map kept as the knowledge graph's slice whose link is stale: its call
# is made on a project holding that map (*StaleSlice*), and its `link` is the stale step's old id.
STALE_TOOL = "ux-map.relink_stale_step"
# The tools the UX schema leaves no call that changes the map: a transition leads from one screen to one screen, each
# required (schema.yaml transition from_screen and to_screen), so a link is refused while it leads to one and an unlink
# of its last is refused, each naming the relink to make instead. Their calls show the refusal.
REFUSED_BY_SCHEMA = {"transition.link": "LinkNotWritable", "transition.unlink": "LinkRequired"}
REWORDED = ("the Customer opens the book list", "the Customer opens the shelf")


def graph_read_from(files: dict[str, str], folders: dict[str, str] | None = None) -> Graph:
    """A graph of files, each a project file's path and its text, its stories and its UX map read, and each other
    practice folders names, from its folder."""
    with SPEC_FOLDERS.temporary() as folder:
        root = Path(folder).resolve()
        for file, text in files.items():
            (root / file).parent.mkdir(parents=True, exist_ok=True)
            (root / file).write_text(text, encoding="utf-8")
        graph = Graph()
        roots = {"stories": ".", "ux": "ux", **(folders or {})}
        graph.load_files(str(root), list(roots), list(dict.fromkeys(roots.values())))
        return graph


class StaleSlice:
    """The shop's map kept as the knowledge graph's slice by a write older than step places, its interaction's When
    written with no place, and then that step reworded in the scenarios: the When's old id names no step the graph holds."""

    def __init__(self) -> None:
        graph = graph_read_from(FILES)
        self.old_when = next(node for node in graph.practices.named("stories").reading.in_graph.nodes() if node.name == f"when {REWORDED[0]}").node_id
        written = UxGraphSlice(graph).of_file(MAP_FILE)
        for edge in written["practices"]["ux"]["edges"]:
            if edge["kind"] == "when" and edge["child"] == self.old_when:
                edge.pop("facts", None)
        self.ux_map = json.dumps(written, indent=2) + "\n"
        story_file = "story_tests/sell-books/browse-books/browse_books_story.test.md"
        self.files = {story_file: FILES[story_file].replace(*REWORDED)}


@cache
def stale_slice() -> StaleSlice:
    return StaleSlice()


class ShopProject:
    """A throwaway project holding the shop's story map, scenarios and UX map, and beside the map its board and
    mockup's page, or the files beside given in their place, its drawing when drawing is given, and no file whose text is given as none, every format the
    session offers active, whose tools run on a ProjectToolsets as the cdd server answers a chat."""

    def __init__(self, drawing: str = "", ux_map: str = FILES[MAP_FILE], beside: dict | None = None, files: dict | None = None) -> None:
        self._throwaway = ThrowawayProject()
        self.root = self._throwaway.root
        (self.root / ".git").mkdir()
        files = {**FILES, MAP_FILE: ux_map, **(files or {}), **(BESIDE if beside is None else beside), **({DRAWING_FILE: drawing} if drawing else {})}
        for file, text in {".sessions/shop/session.json": json.dumps({"name": "shop"}), **files}.items():
            if text is None:
                continue
            (self.root / file).parent.mkdir(parents=True, exist_ok=True)
            (self.root / file).write_text(text, encoding="utf-8")
        self.server = ProjectToolsets(project=self.root)
        self.server.start([ToolsetReference.parsed(text) for text in TOOLSETS])
        self.server.invoke("sessions.switch", {"name": "shop", "create": True})
        self.graph.active_formats = FORMATS
        # The session's graph read whole, as a chat opening the session reads it, so each tool's time is its edit's.
        ToolCall({}, self.root).session.session_graph.current()

    @property
    def graph(self):
        return ToolCall({}, self.root).session.graph

    @property
    def map_text(self) -> str:
        return (self.root / MAP_FILE).read_text(encoding="utf-8")

    def call_from_chat(self, tool: str, arguments: dict) -> str:
        """tool called as an agent in a chat calls it, its writes in the other formats made after its answer; how a node
        not found, an argument refused or lines not written refused it, else nothing."""
        call = ToolCall(arguments, self.root, ToolRequest(tool=tool, answers_a_chat=True))
        try:
            with CALLS_BEING_ANSWERED.answering(call):
                json.dumps(self.server.answer(tool, call), default=data_of)
            WRITES_AFTER_ANSWER.of(call.session.graph.changes).write_waiting()
        except (LookupError, ValueError, OwnLinesNotWritten) as refused:
            return f"{type(refused).__name__}: {refused}"
        return ""

    def batch_from_chat(self, edits: list[dict]) -> dict:
        """graph.batch called from a chat with edits, through the project's own toolsets, as the cdd server answers it."""
        host = type("ProjectServer", (), {"checkout_toolsets": self.server})()
        call = ToolCall({"edits": edits}, self.root, ToolRequest(tool="graph.batch", mcp_host=host, answers_a_chat=True))
        with CALLS_BEING_ANSWERED.answering(call):
            answer = json.loads(json.dumps(self.server.answer("graph.batch", call), default=data_of))
        WRITES_AFTER_ANSWER.of(call.session.graph.changes).write_waiting()
        return answer

    def close(self) -> None:
        """Remove the project and let go of its sessions, so a run that builds a project for each call keeps none
        of them to its end."""
        self._throwaway.close()

    def failures(self) -> dict:
        """Each active format's failure, by format; none for a format that failed nothing."""
        graph = self.graph
        return {format: graph.changes.failure_of(format) for format in graph.active_formats if graph.changes.failure_of(format)}

    def behind(self) -> dict:
        """How many changes each active format waits for, by format; none for a format that waits for nothing."""
        graph = self.graph
        return {each.key: graph.changes.behind(each) for each in graph.active_fidelity_formats if graph.changes.behind(each)}


class ToolRun:
    """One node tool called from a chat on a shop project of its own: what it raised, the time its call took, whether
    it changed the map's JSON document, and each format's failure and changes waiting after it."""

    def __init__(self, tool: str, arguments: dict, drawing: str = "") -> None:
        if tool == STALE_TOOL:
            stale = stale_slice()
            project, arguments = ShopProject(drawing, stale.ux_map, files=stale.files), {**arguments, "link": stale.old_when}
        else:
            project = ShopProject(drawing)
        before = project.map_text
        started = time.monotonic()
        self.raised = project.call_from_chat(tool, arguments)
        self.took = time.monotonic() - started
        self.changed_map = project.map_text != before
        self.failures = project.failures()
        self.behind = project.behind()
        project.close()


def drawn_shop_map() -> str:
    """The shop's map drawn as its drawing, through the drawio_ux command line."""
    return DrawioUxMap().render(_SHOP_MAP)
