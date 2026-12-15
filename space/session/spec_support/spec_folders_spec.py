"""A spec's own temporary folders are made as tempfile makes them, each held for the process's reaper, and the spec files
of this repository make none with tempfile themselves (card 968f322736bd)."""

import subprocess
import threading
from pathlib import Path

from expects import be_false, be_true, contain, equal, expect, start_with
from mamba import after, before, description, it

from space.session.spec_support.folder_reaper import remove_folder
from space.session.spec_support.spec_folders import SPEC_FOLDERS, FoldersMadeAlone, SpecFolders

_REPOSITORY = Path(__file__).resolve().parents[3]

# The files of a small repository, one for each kind of file the check reads.
_FILES = {
    "shop/cart_spec.py": "import tempfile\n\nfolder = tempfile.mkdtemp(prefix='cart-')\n",
    "shop/till_spec.py": "from tempfile import TemporaryDirectory\n\nwith TemporaryDirectory() as folder:\n    pass\n",
    "shop/shelf_spec.py": "from space.session.spec_support.spec_folders import SPEC_FOLDERS\n\nfolder = SPEC_FOLDERS.made('shelf-')\n",
    "shop/receipt_examples.py": "import tempfile\n\nwith tempfile.TemporaryDirectory() as folder:\n    pass\n",
    "story_tests/sell/buy_story.test.py": "import tempfile\n\nfolder = tempfile.mkdtemp()\n",
    "shop/cart.py": "import tempfile\n\nfolder = tempfile.mkdtemp(prefix='orders-')\n",
}


class _HeldFolders:
    """Keeps the folders it is told to hold, in place of the reaper."""

    def __init__(self) -> None:
        self.held: list[Path] = []

    def hold(self, folder: Path) -> None:
        self.held.append(folder)


with description("the temporary folders a spec makes for itself") as self:
    with before.each:
        self.held = _HeldFolders()
        self.folders = SpecFolders(self.held)

    with description("a folder made"):
        with before.each:
            self.folder = Path(self.folders.made("cart-"))

        with after.each:
            remove_folder(self.folder)

        with it("should be named as spec support names the folders its reaper removes, then the spec's prefix"):
            expect(self.folder.name).to(start_with("cdd-s-cart-"))

        with it("should be held for the reaper"):
            expect(self.held.held).to(equal([self.folder]))

    # Card 816e2b407085: the cdd home `python -m harness.mcp.spec_support install` prints for a spec in another language
    # was removed by the install process's reaper as soon as the command returned; the spec's stop command removes it.
    with description("a folder made to outlive this process, for another process to remove"):
        with before.each:
            self.folder = Path(self.folders.made_to_outlive("home-"))

        with after.each:
            remove_folder(self.folder)

        with it("should be named as spec support names the folders its reaper removes, then the spec's prefix"):
            expect(self.folder.name).to(start_with("cdd-s-home-"))

        with it("should not be held for the reaper"):
            expect(self.held.held).to(equal([]))

        with it("should be left by a removal of the folders made since before it was made"):
            since = self.folders.since()
            folder = Path(self.folders.made_to_outlive("home-"))
            since.remove()
            expect(folder.is_dir()).to(be_true)
            remove_folder(folder)

    with description("a temporary folder whose with block has ended"):
        with before.each:
            # Mamba reads a with block on an attribute of an attribute as its own, so the folder is named first.
            temporary = self.folders.temporary("till-")
            with temporary as folder:
                self.folder = Path(folder)
                self.existed = self.folder.is_dir()

        with it("should be there inside the block"):
            expect(self.existed).to(be_true)

        with it("should be held for the reaper"):
            expect(self.held.held).to(equal([self.folder]))

        with it("should be gone"):
            expect(self.folder.exists()).to(be_false)

    # Card 589cbdc36d95: an example that makes its project in a before.each, and a describe with many such examples,
    # removes them all with one line in its after.each, instead of one rmtree for each context.
    with description("the folders made since an example began, once it ends"):
        with before.each:
            self.earlier = Path(self.folders.made("shelf-"))
            self.since = self.folders.since()
            self.made = [Path(self.folders.made("cart-")), Path(self.folders.temporary("till-").name)]
            (self.made[0] / "receipt.txt").write_text("paid\n", encoding="utf-8")
            self.since.remove()

        with after.each:
            remove_folder(self.earlier)

        with it("should each be gone, with what it held"):
            expect([folder.exists() for folder in self.made]).to(equal([False, False]))

        with it("should leave a folder made before it began"):
            expect(self.earlier.is_dir()).to(be_true)

        with it("should let the next example remove the folders it made, and only those"):
            after = self.folders.since()
            made = Path(self.folders.made("box-"))
            after.remove()
            expect([self.earlier.is_dir(), made.exists()]).to(equal([True, False]))

        with it("should leave a folder another thread made meanwhile, for that thread to remove"):
            since = self.folders.since()
            made = []
            maker = threading.Thread(target=lambda: made.append(Path(self.folders.made("other-"))))
            maker.start()
            maker.join()
            since.remove()
            try:
                expect(made[0].is_dir()).to(be_true)
            finally:
                remove_folder(made[0])

    with description("a helper function that makes folders and is cleaned"):
        with it("should remove them once it answers, and answer what it answered"):
            folders = SpecFolders(_HeldFolders())

            @folders.cleaned
            def helper() -> Path:
                return Path(folders.made("helped-"))

            folder = helper()
            expect(folder.exists()).to(be_false)

    with description("a block that removes the folders made inside it"):
        with it("should remove them when the block ends, and leave one made before it"):
            folders = SpecFolders(_HeldFolders())
            before = Path(folders.made("before-"))
            with folders.removing_those_made():
                inside = Path(folders.made("inside-"))
            try:
                expect([before.is_dir(), inside.exists()]).to(equal([True, False]))
            finally:
                remove_folder(before)

    with description("a folder another thread makes while this thread's folders are removed"):
        with it("should not be dropped from the list, so the next removal still finds it"):
            folders = SpecFolders(_HeldFolders())
            since = folders.since()
            first = Path(folders.made("one-"))
            made = []
            release = threading.Event()
            started = threading.Event()

            def other() -> None:
                started.set()
                release.wait()
                made.append(Path(folders.made("other-")))

            maker = threading.Thread(target=other)
            maker.start()
            started.wait()
            since.remove()
            release.set()
            maker.join()
            try:
                expect(folders._made[-1][1]).to(equal(made[0]))
            finally:
                remove_folder(made[0])
                remove_folder(first)

        with it("should keep every folder two threads make together in the list"):
            folders = SpecFolders(_HeldFolders())
            threads = [threading.Thread(target=lambda: [folders.made("t-") for _ in range(20)]) for _ in range(4)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
            made = [folder for _maker, folder in folders._made]
            try:
                expect(len(made)).to(equal(80))
            finally:
                for folder in made:
                    remove_folder(folder)

    with description("a thread that ended before another began"):
        with it("should not have its folders removed by the thread that came after it"):
            folders = SpecFolders(_HeldFolders())
            since = folders.since()
            made = []
            old = threading.Thread(target=lambda: made.append(Path(folders.made("old-"))))
            old.start()
            old.join()
            removed = []

            def newer() -> None:
                folders.remove_from(0, threading.current_thread())
                removed.append(made[0].exists())

            thread = threading.Thread(target=newer)
            thread.start()
            thread.join()
            try:
                expect(removed).to(equal([True]))
            finally:
                since.remove()
                remove_folder(made[0])


with description("the spec files of a repository that make temporary folders"):
    with before.all:
        self.root = Path(SPEC_FOLDERS.made("made-alone-"))
        for name, text in _FILES.items():
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_text(text, encoding="utf-8")
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        subprocess.run(["git", "add", "."], cwd=self.root, check=True)
        self.files = FoldersMadeAlone(self.root).files()

    with after.all:
        # remove_folder clears the read-only files git keeps its objects in, which rmtree leaves.
        remove_folder(self.root)

    with it("should name a spec calling tempfile.mkdtemp itself"):
        expect(self.files).to(contain("shop/cart_spec.py"))

    with it("should name a spec importing TemporaryDirectory from tempfile"):
        expect(self.files).to(contain("shop/till_spec.py"))

    with it("should name the examples a spec imports, and a story test"):
        expect(self.files).to(contain("shop/receipt_examples.py", "story_tests/sell/buy_story.test.py"))

    with it("should name neither a spec making its folders through spec support nor production code"):
        expect(self.files).to(equal(sorted([
            "shop/cart_spec.py", "shop/receipt_examples.py", "shop/till_spec.py", "story_tests/sell/buy_story.test.py",
        ])))


with description("the spec files of this repository"):
    with before.all:
        # Searched once, outside the example's time: git grep over the whole repository takes about a tenth of a second.
        self.files = FoldersMadeAlone(_REPOSITORY).files()

    with it("should name none making a temporary folder with tempfile itself"):
        expect(self.files).to(equal([]))
