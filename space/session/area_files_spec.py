"""The files a session's areas hold (*AreaFiles*), each named from the project's top: what a page lists, a delete may take
and a check runs on. Which files a node of an area is written in is the knowledge graph's to say, and is checked on a
real one in session_filter_heavy_spec.py."""
from expects import equal, expect
from mamba import before, context, description, it

from space.session.area_files import AreaFiles

STORY_MAP = ".context/story-map.md"
FILL_CART = "story_tests/sell-books/fill-cart"


with description("the files of a session's areas") as self:
    with context("holding the story map's file and a sub-epic's folder of story tests"):
        with before.each:
            self.areas = AreaFiles([STORY_MAP], [FILL_CART])

        with it("should hold that file and every file in that folder, one written later among them"):
            expect([self.areas.holds(path) for path in (STORY_MAP, f"{FILL_CART}/add_book_story.test.md", f"{FILL_CART}/new/new_story.test.py")]).to(equal([True, True, True]))

        with it("should hold no file beside them, nor one in a folder whose name only starts the same"):
            expect([self.areas.holds(path) for path in ("README.md", "story_tests/sell-books/pay/pay_story.test.md", f"{FILL_CART}-again/a.md")]).to(equal([False, False, False]))

        with it("should name, of a folder holding one of them and more, only what the areas hold there"):
            expect(self.areas.within("story_tests")).to(equal([FILL_CART]))

        with it("should name a folder inside one of theirs as it is"):
            expect(self.areas.within(f"{FILL_CART}/new")).to(equal([f"{FILL_CART}/new"]))

        with it("should name nothing of a folder the areas hold nothing in"):
            expect(self.areas.within("shop")).to(equal([]))

        with it("should name all they hold of the project's top"):
            expect(self.areas.within("")).to(equal([STORY_MAP, FILL_CART]))

    with context("of a session no area of which holds anything"):
        with it("should hold every file, and name every folder as it is"):
            areas = AreaFiles.whole()
            expect([areas.holds("README.md"), areas.holds("C:/elsewhere/notes.md"), areas.within("shop"), areas.within("")]).to(equal([True, True, ["shop"], [""]]))
