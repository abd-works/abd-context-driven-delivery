"""A story test whose whole path is longer than Windows opens plainly, 260 characters or more, read into the graph by
the Stories reading of the working copy, on the real disk: on a machine with long paths switched off, Python answers
that such a file is not there, though git wrote it, and the whole read stopped on it (#162)."""

import shutil
from pathlib import Path

from expects import be_above_or_equal, contain, equal, expect
from mamba import after, before, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices a graph holds
from harness.graph.file_lines import long_path
from harness.graph.graph import Graph
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.copied_tree import copy_tree

_BOOKSHOP = Path(__file__).resolve().parents[1] / "fixtures" / "bookshop"
_STORY_TEST = "change_cart_line_quantity_story.test.md"
_ADD_BOOKS = Path("story_tests") / "fill-cart" / "add-books"
# The folder the story test is moved into below its sub-epic, deep enough that its whole path passes 270 characters.
_DEEP_FOLDER = "change-cart-line-quantity-kept-in-a-folder-whose-name-is-long-enough-to-pass-the-windows-limit"
_SCENARIO = "Cart total follows the quantity"
_LONGEST = 270


with description("a story test whose whole path is longer than Windows opens plainly") as self:
    with before.all:
        self.folder = SPEC_FOLDERS.made()
        self.root = Path(self.folder).resolve() / "bookshop"
        copy_tree(_BOOKSHOP, self.root)
        deep = self.root / _ADD_BOOKS / _DEEP_FOLDER / _DEEP_FOLDER
        self.moved = deep / _STORY_TEST
        long_path(deep).mkdir(parents=True)
        shutil.move(str(self.root / _ADD_BOOKS / _STORY_TEST), str(long_path(self.moved)))
        self.named = self.moved.relative_to(self.root).as_posix()
        graph = Graph()
        graph.load_working_copy(str(self.root), {"stories": str(self.root)}, force=True)
        stories = graph.practices.named("stories").reading.in_graph
        self.scenarios = [node for node in stories.nodes() if node.name == _SCENARIO]

    with after.all:
        shutil.rmtree(long_path(self.folder), ignore_errors=True)

    with it("should be longer than the 270 characters this spec is about"):
        expect(len(str(self.moved))).to(be_above_or_equal(_LONGEST))

    with it("should give the graph the scenarios it writes"):
        expect([node.name for node in self.scenarios]).to(contain(_SCENARIO))

    with it("should name its file from the project's root in its plain form"):
        expect([node.source.file for node in self.scenarios]).to(equal([self.named]))
