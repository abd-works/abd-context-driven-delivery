"""The files whose text gives a name to something (*FilesNaming*), which a search by name reads before it answers."""

from pathlib import Path

from expects import be_empty, equal, expect
from mamba import after, before, description, it

from harness.graph.files_naming import FilesNaming
from space.session.spec_support.spec_folders import SPEC_FOLDERS

FILES = {
    "cart.py": "class Cart:\n    def add(self, title: str) -> None:\n        self.title = title\n",
    "cart_page.ts": "export class CartPage {}\n",
    "story-map.md": "# (E) Sell Books\n\n### (S) Shopper --> Empty Cart\n",
    "notes.py": "# the till says what is in the cart\nTOTAL = 3\n",
}

with description("the files whose text names something") as self:
    with before.all:
        self.folder = SPEC_FOLDERS.temporary()
        root = Path(self.folder.name)
        for name, text in FILES.items():
            (root / name).write_text(text, encoding="utf-8")
        self.files = [*(root / name for name in FILES), root / "gone.py"]

    with after.all:
        self.folder.cleanup()

    def named(self, text: str) -> list[str]:
        return [file.name for file in FilesNaming(self.files, text).best_first]

    with it("should come with the one naming that very name first, then those whose name holds it"):
        expect(self.named("cart")).to(equal(["cart.py", "cart_page.ts", "story-map.md", "notes.py"]))

    with it("should hold the file of an operation"):
        expect(self.named("add")).to(equal(["cart.py"]))

    with it("should leave out a file that only uses the word in its code"):
        expect(self.named("TOTAL")).to(be_empty)

    with it("should take letters a pattern reads as signs as they are"):
        expect(self.named("a.d")).to(be_empty)
