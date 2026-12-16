"""A module card rendered again by the markdown format's adapter for one edit of its module, as a node edit writes it
over the card's lines: the card read into the module it writes, the edit made on it, and the card rendered before and
after it, every line the module does not hold kept as written (card a837428e44a2)."""

import shutil
from pathlib import Path

from expects import be_empty, contain, equal, expect
from mamba import after, before, description, it

from cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model import MarkdownCleanEngineeringModel, MarkdownModule
from cdd_guidance.practices.clean_engineering.model.markdown.module_card_lines import ModuleFactNotWritable
from harness.graph.fidelities_disagree import FidelitiesDisagree
from harness.graph.graph import Graph
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.spec_folders import SPEC_FOLDERS

CARD = [
    "# src/shop",
    "*Cart* is what a customer fills.",
    "",
    "- **Purpose:** Sell books.",
    "- **Seam (terms):** Cart",
    "- **Dependencies (one-way):** catalogue",
    "",
    "## Constraint",
    "",
    "Use Cart only.",
]

PLAIN_CARD = [
    "# shop",
    "",
    "A shop that sells books.",
    "",
    "## Constraint",
    "",
    "Use Cart only.",
]


def _edited(operation: str, card: list[str] = CARD, **arguments: object) -> tuple[list[str], list[str]]:
    """The card as the markdown adapter renders it before operation's edit of its module and after it."""
    module = MarkdownModule("shop", 1)
    read = module.span_read(card, MarkdownCleanEngineeringModel)
    before = module.span_render(read)
    module.span_edited(read, operation, arguments)
    return before, module.span_render(read)


def _changed(before: list[str], after: list[str]) -> list[tuple[str, str]]:
    """Each line the render changed, as it was and as it is, by its place; a line added or taken out is paired with an
    empty one."""
    return [(was, now) for was, now in zip(before + [""] * (len(after) - len(before)), after + [""] * (len(before) - len(after))) if was != now]


with description("a module card rendered again for one edit of its module"):
    with description("that renames the module"):
        with it("should write the new name as the last part of the path its heading names, every other line as it was"):
            expect(_changed(*_edited("rename", name="store"))).to(equal([("# src/shop", "# src/store")]))

    with description("that writes its description"):
        with it("should write the description as its purpose bullet, every other line as it was"):
            expect(_changed(*_edited("edit_description", description="Sell books and gifts."))).to(equal([("- **Purpose:** Sell books.", "- **Purpose:** Sell books and gifts.")]))

    with description("that writes its description on a card with no purpose bullet"):
        with it("should put a purpose bullet after the paragraph under its heading"):
            _before, after = _edited("edit_description", card=PLAIN_CARD, description="Sell books.")
            expect(after).to(equal(["# shop", "", "A shop that sells books.", "", "- **Purpose:** Sell books.", "", "## Constraint", "", "Use Cart only."]))

    with description("that names its dependencies"):
        with it("should write them on its dependencies bullet, every other line as it was"):
            expect(_changed(*_edited("set_dependencies", dependencies=["catalogue", "payments"]))).to(equal([("- **Dependencies (one-way):** catalogue", "- **Dependencies (one-way):** catalogue, payments")]))

    # Card 3b357e31f97e: a module's stereotypes had no tool, so they could only be written on its card by hand.
    with description("that gives the module stereotypes"):
        with it("should write them after the name its heading names, every other line as it was"):
            expect(_changed(*_edited("set_stereotypes", stereotypes=["Bounded Context", "Core"]))).to(equal([("# src/shop", "# src/shop <<Bounded Context>> <<Core>>")]))

    with description("whose heading names stereotypes already"):
        with it("should read them as the module's, its name without them"):
            module = MarkdownModule("shop", 1)
            read = module.span_read(["# src/shop <<Core>>", *CARD[1:]], MarkdownCleanEngineeringModel)
            expect((read.name, read.stereotypes)).to(equal(("src/shop", ["Core"])))

        with it("should write the ones given in their place"):
            _before, after = _edited("set_stereotypes", card=["# src/shop <<Core>>", *CARD[1:]], stereotypes=["Generic"])
            expect(after[0]).to(equal("# src/shop <<Generic>>"))

        with it("should take them all off when given none"):
            _before, after = _edited("set_stereotypes", card=["# src/shop <<Core>>", *CARD[1:]], stereotypes=[])
            expect(after).to(equal(CARD))

    with description("that names no dependencies"):
        with it("should take its dependencies bullet out"):
            _before, after = _edited("set_dependencies", dependencies=[])
            expect([line for line in after if "Dependencies" in line]).to(be_empty)

    with description("that writes its language, with prose below its bullets"):
        with it("should write the lines that open the card, the prose below as it was"):
            _before, after = _edited("edit_field", card=[*CARD[:6], "", "The shop opened in 1999.", *CARD[6:]], field="language", text="*Cart* is the basket.")
            expect(after).to(equal(["# src/shop", "", "*Cart* is the basket.", "", *CARD[3:6], "", "The shop opened in 1999.", *CARD[6:]]))

    with description("that writes its constraint on a card that keeps it on a bullet"):
        with it("should write it on the bullet"):
            _before, after = _edited("edit_field", card=[*CARD[:6], "- **Constraint:** Use Cart only."], field="constraint", text="Fill one Cart.")
            expect(after).to(equal([*CARD[:6], "- **Constraint:** Fill one Cart."]))

    with description("whose card keeps the bullets of its parts, and none of its own"):
        with it("should write each as a bullet of its own above its parts, their bullets as they were"):
            parts = ["## Till", "", "- **Purpose:** Take money.", "- **Seam (terms):** Till", "- **Dependencies (one-way):** bank"]
            written = [
                _edited(operation, card=["# src/shop", "*Shop* sells.", "", *parts], **arguments)[1]
                for operation, arguments in (
                    ("edit_description", {"description": "Sell books."}),
                    ("edit_field", {"field": "seam_terms", "text": '["Cart"]'}),
                    ("set_dependencies", {"dependencies": ["catalogue"]}),
                )
            ]
            bullets = ("- **Purpose:** Sell books.", "- **Seam (terms):** Cart", "- **Dependencies (one-way):** catalogue")
            expect(written).to(equal([["# src/shop", "*Shop* sells.", "", bullet, "", *parts] for bullet in bullets]))

    # Card c482c64b2805: a language edit of cdd_guidance/actions, whose card opens with prose and writes no Purpose bullet,
    # was refused as one of its description, and said nothing to do.
    with description("that writes its language on a card with no purpose bullet"):
        with it("should be refused naming the language, and the edit that makes room for it"):
            try:
                _edited("edit_field", card=PLAIN_CARD, field="language", text="*Cart* is the basket.")
                refusal = ""
            except ModuleFactNotWritable as refused:
                refusal = f"{refused.fact}: {refused}"
            expect(refusal).to(contain("language: the language of module 'shop' was not written", "Write the description first with module.edit_description"))


with description("a module whose card names it otherwise than its folder"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / "shop" / ".context").mkdir(parents=True)
        (self.root / "shop" / ".context" / "module-context.md").write_text("# store\n\n- **Purpose:** Sell books.\n", encoding="utf-8")
        (self.root / "shop" / "cart.py").write_text("class Cart:\n    pass\n", encoding="utf-8")
        graph = Graph()
        graph.load_files(str(self.root), ["clean_engineering"], ["shop/.context/module-context.md", "shop/cart.py"])
        self.module = next(node for node in graph.practices.named("clean_engineering").reading.in_graph.nodes("Module"))

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should be named as its card names it"):
        expect(self.module.name).to(equal("store"))

    with it("should warn that the code keeps it in its folder of the old name"):
        expect([(each.fidelity, each.kept_in) for each in FidelitiesDisagree(self.module).warnings]).to(equal([("code", "shop")]))

    with it("should be written in its card in the markdown format"):
        expect(self.module.places["markdown"].file).to(equal("shop/.context/module-context.md"))

    with description("whose code is generated again into a folder of the card's name, then read afresh"):
        with it("should warn no more"):
            (self.root / "shop").rename(self.root / "store")
            graph = Graph()
            graph.load_files(str(self.root), ["clean_engineering"], ["store/.context/module-context.md", "store/cart.py"])
            module = next(node for node in graph.practices.named("clean_engineering").reading.in_graph.nodes("Module"))
            expect(FidelitiesDisagree(module).warnings).to(be_empty)
