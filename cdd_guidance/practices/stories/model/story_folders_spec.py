"""StoryFolders: where the files of a project's stories sit, told by each story's path, every folder listed once. Making
this repository's story map from a graph opened by names took 1.3 s, most of it the same folders listed again for each
story, and a batch of five story edits makes it twelve times (card 33c0429ed024)."""

import os
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from expects import be_empty, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.story_folders import StoryFolders
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_FILES = ("pay/pay_story.test.md", "pay/by-card/notes.md", "pay/by-card/deep/by_card_story.test.py", "pay/by-card/node_modules/kept.py", "ship/ship_story.test.md")


class ShopFolders:
    """A project whose story tests hold _FILES, with how many times each of its folders is listed."""

    def __init__(self) -> None:
        self._folder = SPEC_FOLDERS.temporary()
        self.tests = Path(self._folder.name).resolve() / "story_tests"
        for file in _FILES:
            (self.tests / file).parent.mkdir(parents=True, exist_ok=True)
            (self.tests / file).write_text("", encoding="utf-8")
        self.folders = StoryFolders(self.tests.parent)
        self.listed: Counter[str] = Counter()

    def settled(self) -> None:
        """Every folder's modification time set a minute back, as the folders of a project nobody changed lately."""
        minute_ago = os.stat(self.tests).st_mtime - 60
        for folder in [self.tests, *(path for path in self.tests.rglob("*") if path.is_dir())]:
            os.utime(folder, (minute_ago, minute_ago))

    def read_again(self) -> None:
        """The folders made again, as each read of the story map makes them, with no folder listed yet."""
        self.folders = StoryFolders(self.tests.parent)
        self.listed.clear()

    def files_of(self, story: str) -> list[str]:
        listed = os.scandir

        def counted(folder: str) -> object:
            self.listed[Path(folder).name] += 1
            return listed(folder)

        with patch.object(os, "scandir", counted):
            return [path.relative_to(self.tests).as_posix() for path in self.folders.files_of(story)]

    def removed(self) -> None:
        self._folder.cleanup()


with description("the folders a project's stories are written in") as self:
    with before.all:
        self.shop = ShopFolders()
        self.by_card, self.by_cash = self.shop.files_of("pay/by-card"), self.shop.files_of("pay/by-cash")
        self.unwritten = self.shop.files_of("return/send-back")

    with after.all:
        self.shop.removed()

    with it("should give a story the files of its epic's folder and all those of its own, but those no scan enters"):
        expect(self.by_card).to(equal(["pay/by-card/deep/by_card_story.test.py", "pay/by-card/notes.md", "pay/pay_story.test.md"]))

    with it("should give a story with no folder of its own the files of its epic's"):
        expect(self.by_cash).to(equal(["pay/pay_story.test.md"]))

    with it("should give a story whose epic has no folder none"):
        expect(self.unwritten).to(be_empty)

    with context("asked for several stories"):
        with it("should list each folder once"):
            expect({folder: times for folder, times in self.shop.listed.items() if times > 1}).to(be_empty)

        with it("should list no folder a story has none of"):
            expect([folder for folder in self.shop.listed if folder in ("return", "send-back", "by-cash")]).to(be_empty)

    with context("made again for the next read, with no folder changed since"):
        with before.all:
            self.shop.settled()
            self.shop.read_again()
            self.shop.files_of("pay/by-card")
            self.shop.read_again()
            self.again = self.shop.files_of("pay/by-card")

        with it("should give a story the same files"):
            expect(self.again).to(equal(self.by_card))

        with it("should list no folder again"):
            expect(dict(self.shop.listed)).to(be_empty)
