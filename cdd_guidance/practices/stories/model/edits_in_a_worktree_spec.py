"""The Stories edits of a session that works in a worktree beside the main clone write what they write in the main
clone: each file an edit names is a file of the session's own checkout. A step taken out there failed, since the edit
named its file from the main clone and its story test from the worktree."""

from expects import equal, expect
from mamba import after, before, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import BARE_STORY, COPIES, DRAWIO, EPIC, FIRST, MAP, ONE_BOOK, OPENED, OTHER_STORY, PAYING, SCENARIOS, STORY, WHITEBOARD, Shop
from space.session.spec_support.spec_folders import SPEC_FOLDERS

FILL_CART, CHECK_OUT = f"{EPIC}/fill-cart", f"{EPIC}/check-out"
FILL_CART_FOLDER = f"story_tests/{FILL_CART}"
EMPTYING = f"{FILL_CART_FOLDER}/empty-cart/empty_cart_story.test.md"
# The folder a move of an older CDD left, with a story file in it, which epic.move_story_tests moves.
LEFT_BEHIND = f"{EPIC}/pick-books"
_LEFT_FILE = f"story_tests/{LEFT_BEHIND}/browse-books/browse_books_story.test.md"
CHANGING = f"{FILL_CART_FOLDER}/change-quantity/change_quantity_story.test.md"
BOOK_STORY = f"{FILL_CART}/put-book-in-cart"
_CART, _BOOK = "ordering/cart/cart", "ordering/book/book"
_ADDED = f"{STORY}/add-a-gift"


def _at(read_path: str, file: str = SCENARIOS) -> dict[str, str]:
    return {"file": file, "read_path": read_path}


# Each edit with the node it is made on and what it takes, one after the other on one Bookshop, so each kind of edit that
# also writes the story tests, the drawings or another file is made once.
_EDITS = [
    ("step.remove", _at(f"{ONE_BOOK}/step-3"), {}),
    ("step.rename", _at(f"{ONE_BOOK}/step-2"), {"name": "the Customer adds Grand Atlas"}),
    ("step.new_continuation", _at(f"{ONE_BOOK}/step-2"), {"keyword": "and", "text": "the Customer looks again"}),
    ("step.link", _at(f"{ONE_BOOK}/step-1"), {"relation": "names", "target": _CART}),
    ("step.relink", _at(f"{ONE_BOOK}/step-1"), {"relation": "names", "old": _CART, "new": _BOOK}),
    ("step.unlink", _at(f"{ONE_BOOK}/step-1"), {"relation": "names", "target": _BOOK}),
    ("scenario.new_step", _at(ONE_BOOK), {"step_type": "then", "text": "the Cart total is 20"}),
    ("scenario.new_background", _at(ONE_BOOK), {"name": "background", "givens": ["Given a full shelf"]}),
    ("story.new_background", _at(STORY, MAP), {"name": "background", "givens": ["Given a Clerk"]}),
    ("background.new_given", _at(f"{STORY}/background"), {"given": "Given a till"}),
    ("background.remove", _at(f"{STORY}/background"), {}),
    ("story.new_scenario", _at(STORY), {"name": "Add a gift"}),
    ("scenario.new_step", _at(_ADDED), {"step_type": "when", "text": "the Customer adds a gift"}),
    ("scenario.move_before", _at(_ADDED), {"other": _at(ONE_BOOK)}),
    ("scenario.make_outline", _at(_ADDED), {}),
    ("scenario.make_plain", _at(_ADDED), {}),
    ("scenario.rename", _at(_ADDED), {"name": "Add a present"}),
    ("scenario.new_example", _at(COPIES), {"cells": {"example": "six copies", "copies": "6", "total": "30"}}),
    ("example.edit_field", _at(f"{COPIES}/two-copies"), {"field": "copies", "text": "3"}),
    ("example.rename", _at(f"{COPIES}/two-copies"), {"name": "three copies"}),
    ("example.remove", _at(f"{COPIES}/six-copies"), {}),
    ("scenario.new_column", _at(COPIES), {"name": "gift", "before": "total", "cells": {"three copies": "a card"}}),
    ("scenario.rename_column", _at(COPIES), {"column": "copies", "name": "quantity"}),
    ("scenario.move_column", _at(COPIES), {"column": "total", "before": "quantity"}),
    ("scenario.remove_column", _at(COPIES), {"column": "gift"}),
    ("story.new_example", _at(STORY), {"cells": {"title": "Short Story", "price": "3", "gift": "none"}}),
    ("story.edit_field", _at(STORY), {"field": "notes", "text": "A Customer may buy ten."}),
    ("story.change_kind", _at(STORY, MAP), {"kind": "system"}),
    ("story.change_actor", _at(STORY, MAP), {"actor": "Clerk"}),
    ("scenario.remove", _at(OPENED), {"with_code": True}),
    ("story.rename", _at(STORY, MAP), {"name": "Put Book In Cart"}),
    ("story.move_before", _at(BARE_STORY, MAP), {"other": _at(OTHER_STORY, MAP)}),
    ("story.new_scenario", _at(BARE_STORY, MAP), {"name": "Empty it"}),
    ("scenario.new_step", _at(f"{BARE_STORY}/empty-it", EMPTYING), {"step_type": "when", "text": "the Customer empties the Cart"}),
    ("story.make_story_test", _at(BARE_STORY, EMPTYING), {}),
    ("story.write_missing_scenarios", _at(BARE_STORY, EMPTYING), {}),
    ("story.remove_story_test", _at(BARE_STORY, EMPTYING), {}),
    ("story.move_under", _at(BARE_STORY, MAP), {"parent": _at(CHECK_OUT, MAP)}),
    ("story.move_scenarios_to", _at(OTHER_STORY, MAP), {"into": f"{FILL_CART_FOLDER}/change-quantity/change_quantity_story.test.md"}),
    ("scenario.move_under", _at(f"{OTHER_STORY}/change-to-two-copies", CHANGING), {"parent": _at(BOOK_STORY)}),
    ("increment.add_story", _at(FIRST, MAP), {"story": _at(OTHER_STORY, MAP)}),
    ("increment.move_story", _at(FIRST, MAP), {"story": _at(OTHER_STORY, MAP), "before": PAYING}),
    ("increment.change_story", _at(FIRST, MAP), {"story": _at(OTHER_STORY, MAP), "other": _at(f"{CHECK_OUT}/empty-cart", MAP)}),
    ("increment.remove_story", _at(FIRST, MAP), {"story": _at(f"{CHECK_OUT}/empty-cart", MAP)}),
    ("epic.rename", _at(FILL_CART, MAP), {"name": "Choose Books"}),
    ("epic.move_under", _at(f"{EPIC}/choose-books", MAP), {"parent": _at(CHECK_OUT, MAP)}),
    ("epic.move_story_tests", _at(f"{CHECK_OUT}/choose-books", MAP), {"old_path": LEFT_BEHIND}),
    ("increment.rename", _at(FIRST, MAP), {"name": "First Release"}),
    ("epic.new_story", _at(CHECK_OUT, MAP), {"name": "Pay Cash", "actor": "Customer"}),
    ("story.remove", _at(f"{CHECK_OUT}/pay-cash", MAP), {}),
]


def _edited(shop: Shop) -> dict[str, dict[str, str]]:
    """Each file and drawing of shop after each edit, what refused it, and the changes the log holds by then, by edit."""
    (shop.root / _LEFT_FILE).parent.mkdir(parents=True)
    (shop.root / _LEFT_FILE).write_text("# Sub-epic: Choose Books\n\n## Story: Browse Books\n\n### Behaviors\n\n#### Scenario: Browse\n\n*When* the Customer browses\n", encoding="utf-8")
    after_each = {}
    for at, (tool, node, given) in enumerate(_EDITS):
        try:
            shop.call(tool, **node, **given)
            refused = ""
        except Exception as error:  # what an edit fails with is what the spec compares
            refused = f"{type(error).__name__}: {error}"
        logged = [(change.operation, change.file) for change in shop.graph.changes.after(0)]
        after_each[f"{at} {tool}"] = {"refused": refused.replace(shop.root.as_posix(), "@").replace(str(shop.root), "@"), "logged": logged, **{file: shop.text(file) for file in [*shop.files, DRAWIO, WHITEBOARD]}}
    return after_each


with description("the Stories edits of a session that works in a worktree") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.in_clone, self.in_worktree = _edited(Shop()), _edited(Shop(in_a_worktree=True))

    with after.all:
        self.made.remove()

    with it("should each write the files of the worktree as they write those of a main clone"):
        expect(self.in_worktree).to(equal(self.in_clone))

    with it("should each be logged with its file named from the worktree's top, never by its whole path"):
        named = {file for said in self.in_worktree.values() for _, file in said["logged"]}
        expect(named).to(equal({MAP, SCENARIOS, EMPTYING, CHANGING}))

    with it("should each be made"):
        expect({edit: said["refused"] for edit, said in self.in_worktree.items() if said["refused"]}).to(equal({}))
