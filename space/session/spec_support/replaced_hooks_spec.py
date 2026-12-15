"""Mamba makes each hook of a describe a method named for its kind, so a second ``before.all`` in one describe replaces
the first, and only the last runs: a spec given a second hook to remove its folders lost the hook that made or closed
them, with nothing failing (card 668e0259fb4f). *ReplacedHooks* names each such hook."""

import subprocess
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, description, it

from space.session.spec_support.folder_reaper import remove_folder
from space.session.spec_support.replaced_hooks import ReplacedHooks
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_REPOSITORY = Path(__file__).resolve().parents[3]

_TWO_BEFORE_ALL = '''with description("a cart"):
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with before.all:
        self.cart = Cart()

    with it("should be empty"):
        pass
'''

_ONE_OF_EACH = '''with description("a till"):
    with before.all:
        self.till = Till()

    with after.all:
        self.till.close()

    with context("that is open"):
        with before.all:
            self.till.open()

        with before.each:
            self.receipt = self.till.receipt()

        with after.each:
            self.receipt.close()

        with it("should take a payment"):
            pass
'''

_NESTED_TWO_AFTER_EACH = '''with description("a shelf"):
    with context("that is full"):
        with after.each:
            self.shelf.empty()

        with after.each:
            self.made.remove()

        with it("should hold ten books"):
            pass
'''

_FILES = {
    "shop/cart_spec.py": _TWO_BEFORE_ALL,
    "shop/till_spec.py": _ONE_OF_EACH,
    "story_tests/shelve/shelf_story.test.py": _NESTED_TWO_AFTER_EACH,
}


with description("spec files whose describes give one kind of hook twice"):
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.root = Path(SPEC_FOLDERS.made(prefix="replaced-hooks-"))
        for name, text in _FILES.items():
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_text(text, encoding="utf-8")
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        subprocess.run(["git", "add", "."], cwd=self.root, check=True)
        self.hooks = ReplacedHooks(self.root).hooks()

    with after.all:
        # remove_folder clears the read-only files git keeps its objects in, which rmtree leaves.
        remove_folder(self.root)
        self.made.remove()

    with it("should name the first of two before.all hooks of one describe, which the second replaces"):
        expect(self.hooks).to(contain("shop/cart_spec.py:2 before.all"))

    with it("should name the first of two hooks of one kind in a nested context, in a story test"):
        expect(self.hooks).to(contain("story_tests/shelve/shelf_story.test.py:3 after.each"))

    with it("should name no hook of a describe and a context that each give one hook of each kind"):
        expect(self.hooks).to(equal(["shop/cart_spec.py:2 before.all", "story_tests/shelve/shelf_story.test.py:3 after.each"]))


with description("the spec files of this repository"):
    with before.all:
        # Read once, outside the example's time.
        self.hooks = ReplacedHooks(_REPOSITORY).hooks()

    with it("should name no hook another hook of its kind in the same describe replaces"):
        expect(self.hooks).to(equal([]))
