"""The toolsets one repository defines, found by reading its source."""
import shutil
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from harness.annotations.annotation import Destination
from harness.installation.repository_toolsets import RepositoryToolsets, ToolsetUnloadable
from harness.mcp.mcp_annotations import Mcp  # noqa: F401 - defining Mcp makes `mcp` a name install reads, as the installer's process does
from space.session.spec_support.spec_folders import SPEC_FOLDERS


class Ledger(Destination):
    """A publication kind defined only in this spec, as a new publisher would define one."""

    flag = "_ledger"
    channel = "ledger"


def _texts(references: list) -> list[str]:
    """Each reference as the ``module:Class`` text an MCP host is started with."""
    return [str(reference) for reference in references]


with description("a repository's toolsets") as self:
    with before.each:
        self.root = Path(SPEC_FOLDERS.made(prefix="repository-toolsets-"))
        (self.root / "shop").mkdir()

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("with a class whose only annotation is the lowercase mcp alias"):
        with before.each:
            (self.root / "shop" / "cart.py").write_text(
                "from harness.mcp.mcp_annotations import mcp\n\n\nclass Cart:\n    @mcp\n    def total(self) -> int:\n        return 0\n",
                encoding="utf-8",
            )

        with it("should collect the class"):
            expect(_texts(RepositoryToolsets(self.root).references())).to(contain("shop.cart:Cart"))

    with context("with a class whose member carries the Mcp class name"):
        with before.each:
            (self.root / "shop" / "till.py").write_text(
                "from harness.mcp.mcp_annotations import Mcp\n\n\nclass Till:\n    @Mcp\n    def open(self) -> None:\n        pass\n",
                encoding="utf-8",
            )

        with it("should collect the class"):
            expect(_texts(RepositoryToolsets(self.root).references())).to(contain("shop.till:Till"))

    with context("with a class whose member carries a publication kind defined after install was written"):
        with before.each:
            (self.root / "shop" / "books.py").write_text(
                "class Books:\n    @ledger\n    def balance(self) -> int:\n        return 0\n", encoding="utf-8"
            )

        with it("should collect the class"):
            expect(_texts(RepositoryToolsets(self.root).references())).to(contain("shop.books:Books"))

    with context("with a class annotated HostedOnly by its class name"):
        with before.each:
            (self.root / "shop" / "rules.py").write_text(
                "from harness.annotations.annotation import HostedOnly\nfrom harness.mcp.mcp_annotations import mcp\n\n\n"
                "@HostedOnly\nclass Rules:\n    @mcp\n    def check(self) -> None:\n        pass\n",
                encoding="utf-8",
            )

        with it("should leave the class out, as it leaves out one annotated hosted_only"):
            expect(_texts(RepositoryToolsets(self.root).references())).to(equal([]))

    with context("with a class whose file holds a comment written in a code page other than UTF-8"):
        with before.each:
            (self.root / "shop" / "cafe.py").write_bytes(
                b"# caf\xe9 menu\nfrom harness.mcp.mcp_annotations import mcp\n\n\nclass Cafe:\n    @mcp\n    def menu(self) -> int:\n        return 0\n"
            )

        with it("should still collect the class, reading the byte it cannot decode as a replacement character"):
            expect(_texts(RepositoryToolsets(self.root).references())).to(contain("shop.cafe:Cafe"))

    with context("with a toolset whose module fails when it is imported"):
        with before.each:
            (self.root / "broken_tills").mkdir()
            (self.root / "broken_tills" / "broken_till.py").write_text(
                "from harness.mcp.mcp_annotations import mcp\n\nraise RuntimeError('till is broken')\n\n\n"
                "class BrokenTill:\n    @mcp\n    def open(self) -> None:\n        pass\n",
                encoding="utf-8",
            )
            self.toolsets = RepositoryToolsets(self.root)
            self.toolsets.ensure_import_path()
            self.loaded = self.toolsets.classes()

        with it("should keep it among the toolsets it could not load, naming the toolset and the failure"):
            expect([str(unloadable) for unloadable in self.toolsets.unloadable if isinstance(unloadable, ToolsetUnloadable)]).to(
                equal(["broken_tills.broken_till:BrokenTill: RuntimeError: till is broken"])
            )

        with it("should serve the rest without it"):
            expect(self.loaded).to(equal([]))

    with context("with toolsets whose modules read a file a person keeps that cannot be read"):
        with before.each:
            (self.root / "unreadable_tills").mkdir()
            for name in ("first_till", "second_till"):
                (self.root / "unreadable_tills" / f"{name}.py").write_text(
                    "from pathlib import Path\n\nfrom harness.installation.json_file import JsonFileUnreadable\n"
                    "from harness.mcp.mcp_annotations import mcp\n\n"
                    "raise JsonFileUnreadable(Path('runtime.json'), ValueError('Expecting property name'))\n\n\n"
                    f"class {name.title().replace('_', '')}:\n    @mcp\n    def open(self) -> None:\n        pass\n",
                    encoding="utf-8",
                )
            self.toolsets = RepositoryToolsets(self.root)
            self.toolsets.ensure_import_path()
            self.loaded = self.toolsets.classes()

        with it("should stop at the first, since every import after it fails behind the same file"):
            expect([str(unloadable.reference) for unloadable in self.toolsets.unloadable]).to(
                equal(["unreadable_tills.first_till:FirstTill"])
            )

    with context("with a class no annotation names"):
        with before.each:
            (self.root / "shop" / "plain.py").write_text("class Plain:\n    def run(self) -> None:\n        pass\n", encoding="utf-8")

        with it("should collect nothing"):
            expect(_texts(RepositoryToolsets(self.root).references())).to(equal([]))


# Card b5f1327aa861, fix-plan step 11: a cdd server imported a practice's module for the first time after a commit
# changed a class it calls, so the new caller met the old class ("'DesignCanvas' object has no attribute
# 'launch_in_play'"). The server now imports every guidance module when it starts.
with description("a repository's guidance modules, which a cdd server imports when it starts") as self:
    with before.all:
        self.root = Path(SPEC_FOLDERS.made(prefix="repository-guidance-"))
        files = {
            "cdd_guidance/practices/shop/shop.py": "",
            "cdd_guidance/practices/shop/__init__.py": "",
            "cdd_guidance/practices/shop/model/canvas.py": "",
            "cdd_guidance/practices/shop/shop_spec.py": "",
            "cdd_guidance/practices/shop/templates/py/story_test.py": "",
            "cdd_guidance/practices/shop/_examples/sample.py": "",
            "cdd_guidance/practices/shop/model/cart.feature.py": "",
            "cdd_guidance/actions/render/render.py": "",
            "harness/graph/graph.py": "",
        }
        for name, text in files.items():
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_text(text, encoding="utf-8")
        self.modules = RepositoryToolsets(self.root).guidance_modules

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should name each module of the practices and actions by its import name"):
        expect(self.modules).to(equal([
            "cdd_guidance.actions.render.render",
            "cdd_guidance.practices.shop",
            "cdd_guidance.practices.shop.shop",
            "cdd_guidance.practices.shop.model.canvas",
        ]))


# Card 28cdd357a536: the robots the prompt queue starts are defined beside the queue, in tools/prompt_queue/robots, and
# still install as agents with the delivery roles kept in cdd_guidance/agents.
with description("the folders of agent definitions a repository ships") as self:
    with before.all:
        self.folders = RepositoryToolsets(Path("checkout")).agents_folders
        self.root = Path("checkout").resolve()

    with it("should hold the delivery roles in cdd_guidance/agents first"):
        expect(self.folders[0]).to(equal(self.root / "cdd_guidance" / "agents"))

    with it("should hold the robots the prompt queue starts, beside the queue in tools/prompt_queue/robots"):
        expect(self.folders[1:]).to(equal([self.root / "tools" / "prompt_queue" / "robots"]))
