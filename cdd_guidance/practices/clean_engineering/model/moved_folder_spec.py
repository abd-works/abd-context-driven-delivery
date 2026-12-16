"""What the files of a project say once a folder of it is moved: the paths they count from their own folder, the settings,
and each line that still names the old place (card 92a30153e17a)."""

import shutil
from pathlib import Path

from expects import be_empty, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from space.session.spec_support.spec_folders import SPEC_FOLDERS

from cdd_guidance.practices.clean_engineering.model.moved_folder import MovedFolder, path_lines
from cdd_guidance.practices.clean_engineering.model.python.package_imports import ImportCannotFollow

_FILES = {
    "shop/ledger/book.py": "",
    "shop/ledger/page.ts": "",
    "shop/ledger/package.json": "",
    "shop/rates.json": "",
    "tsconfig.json": "",
}


def _moved(folder: MovedFolder, file: str, text: str) -> str:
    return folder.rewritten(file, text)


with description("a folder moved a level deeper"):
    with before.all:
        self.root = Path(SPEC_FOLDERS.made(prefix="spec-"))
        for file, text in _FILES.items():
            (self.root / file).parent.mkdir(parents=True, exist_ok=True)
            (self.root / file).write_text(text, encoding="utf-8")
        self.folder = MovedFolder(self.root, "shop/ledger", "desk/old/ledger")
        self.higher = MovedFolder(self.root, "shop/ledger", "ledger")

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("with a Python file that counts folders up from itself"):
        with it("should count up to the project's root from where it is"):
            expect(_moved(self.folder, "shop/ledger/book.py", "ROOT = Path(__file__).resolve().parents[2]\n")).to(equal("ROOT = Path(__file__).resolve().parents[3]\n"))

        with it("should count to a folder that moves with it as it did"):
            expect(_moved(self.folder, "shop/ledger/book.py", "HERE = Path(__file__).parent\n")).to(equal("HERE = Path(__file__).parent\n"))

        with it("should count fewer once it is higher"):
            expect(_moved(self.higher, "shop/ledger/book.py", "ROOT = Path(__file__).parent.parent.parent\n")).to(equal("ROOT = Path(__file__).parent.parent\n"))

        with it("should be refused when it reaches a folder that is not above it any more"):
            expect(lambda: _moved(self.folder, "shop/ledger/book.py", "SHOP = Path(__file__).parents[1]\n")).to(raise_error(ImportCannotFollow))

    with context("with a script that names a path from its own folder"):
        with it("should lead where it led"):
            expect(_moved(self.folder, "shop/ledger/page.ts", "const rates = resolve(__dirname, '../rates.json');\n")).to(equal("const rates = resolve(__dirname, '../../../shop/rates.json');\n"))

    with context("named by the settings of a script project"):
        with it("should be where they lead, a pattern's end kept"):
            expect(_moved(self.folder, "tsconfig.json", '{"include": ["./shop/ledger/**/*.ts", "shop/*.ts"]}')).to(equal('{"include": ["./desk/old/ledger/**/*.ts", "shop/*.ts"]}'))

    with context("with settings of its own that lead out of it"):
        with it("should lead where they led"):
            expect(_moved(self.folder, "shop/ledger/package.json", '{"extends": "../../tsconfig.json"}')).to(equal('{"extends": "../../../tsconfig.json"}'))

    with context("named in plain words"):
        with it("should be told by each line that names its old place"):
            expect(self.folder.lines_left("notes.txt", "Books.\nSee shop/ledger.\nOr shop\\ledger and shop/ledgers.\n")).to(equal([2, 3]))

        with it("should be told by a path from a file's own folder"):
            expect(self.folder.lines_left("shop/notes.txt", "The books are in ledger/book.py.\n")).to(equal([1]))

        with it("should be told by code that joins its name to a folder held elsewhere, and by no other word of that name"):
            text = "HERE = ROOT / 'shop'\nBOOKS = HERE / \"ledger\"\nRATES = join(HERE, 'ledger', 'rates.json')\nKINDS = ['ledger', 'till']\nOURS = ROOT / 'desk' / 'old' / 'ledger'\n"
            expect(self.folder.lines_left("desk/where.py", text)).to(equal([2, 3]))

        with it("should not be told by a line that names its new place, which ends as the old one"):
            inside = MovedFolder(self.root, "shop/ledger", "old/shop/ledger")
            expect(inside.lines_left("notes.txt", "See old/shop/ledger.\n")).to(be_empty)


with description("the lines that name a path"):
    with it("should be told from the project and from the file's own folder"):
        expect(path_lines("shop/stock/card.md", "shop/notes.md", "See shop/stock/card.md.\n\n[card](stock/card.md)\n")).to(equal("shop/notes.md lines 1, 3"))

    with it("should be empty for a file that names it nowhere"):
        expect(path_lines("shop/stock/card.md", "notes.md", "See shop/card.md.\n")).to(be_empty)
