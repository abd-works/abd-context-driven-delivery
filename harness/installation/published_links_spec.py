"""The addresses in Claude that a design canvas's versions were published to, kept beside them."""
from pathlib import Path

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.installation.json_file import JsonFile
from harness.installation.published_links import ArtifactAddress, PublishedLinks, PublishedLinksUnreadable
from space.session.spec_support.spec_folders import SPEC_FOLDERS


with description("the addresses a folder's design canvas versions were published to") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.folder = Path(SPEC_FOLDERS.made())
        self.file = self.folder / "versions.json"
        self.links = PublishedLinks(JsonFile(self.file))
        self.links.record("version-1", "https://claude.ai/artifact/first")
        self.links.record("version-2", "https://claude.ai/artifact/second")

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with it("should keep each address under its version's name"):
        expect(self.links.of("version-1")).to(equal("https://claude.ai/artifact/first"))

    with it("should keep an address under a new name in the same place in the order"):
        self.links.rename("version-1", "release-1")
        expect(list(self.links.all())).to(equal(["release-1", "version-2"]))

    with context("with what else is kept beside an address"):
        with before.each:
            self.links.record("version-3", "https://claude.ai/artifact/third", beside={"accepted_misses": ["Pay › Pay by card › \"Visa\""]})

        with it("should still read the address back"):
            expect(self.links.of("version-3")).to(equal("https://claude.ai/artifact/third"))

        with it("should keep what was recorded beside it"):
            expect(self.links.beside("version-3")).to(equal({"accepted_misses": ["Pay › Pay by card › \"Visa\""]}))

        with it("should keep nothing beside an address recorded alone"):
            expect(self.links.beside("version-1")).to(equal({}))

        with it("should keep what is beside it under a new name"):
            self.links.rename("version-3", "release-3")
            expect(self.links.beside("release-3")).to(equal({"accepted_misses": ["Pay › Pay by card › \"Visa\""]}))

    with context("with a setting kept in the record beside the addresses"):
        with before.each:
            self.file.write_text('{"keep_one": true, "version-1": "https://claude.ai/artifact/first"}', encoding="utf-8")

        with it("should not read the setting as an address"):
            expect(self.links.all()).to(equal({"version-1": "https://claude.ai/artifact/first"}))

        with it("should keep the setting when it records another address"):
            self.links.record("version-1", "https://claude.ai/artifact/first")
            expect(JsonFile(self.file).read()).to(equal({"keep_one": True, "version-1": "https://claude.ai/artifact/first"}))

    with context("with a record that cannot be read"):
        with before.each:
            self.file.write_text("not json", encoding="utf-8")

        with it("should refuse to read it, naming the file"):
            expect(lambda: self.links.all()).to(raise_error(PublishedLinksUnreadable, contain(str(self.file))))

        with it("should refuse to record another address over it"):
            expect(lambda: self.links.record("version-3", "https://claude.ai/artifact/third")).to(
                raise_error(PublishedLinksUnreadable))

        with it("should leave what the file holds for a person to repair"):
            try:
                self.links.record("version-3", "https://claude.ai/artifact/third")
            except PublishedLinksUnreadable:
                pass
            expect(self.file.read_text(encoding="utf-8")).to(equal("not json"))

    with context("with no record kept yet"):
        with it("should keep no address"):
            expect(PublishedLinks(JsonFile(Path(SPEC_FOLDERS.made()) / "versions.json")).all()).to(equal({}))


# Exploratory testing, ember-05: Claude gives one artifact two addresses, and a comment arrives with the one the person
# opened the board from, so a board published at one form was answered as not CDD's when its comment came at the other.
with description("an address in Claude of a published artifact") as self:
    with before.each:
        self.address = ArtifactAddress("https://claude.ai/code/artifact/ember-board-1")

    with it("should name the same artifact as its address outside Claude Code"):
        expect(self.address.names_same_artifact("https://claude.ai/artifact/ember-board-1")).to(equal(True))

    with it("should name the same artifact as itself with a trailing slash"):
        expect(self.address.names_same_artifact("https://claude.ai/code/artifact/ember-board-1/")).to(equal(True))

    with it("should name the same artifact as itself with a query"):
        expect(self.address.names_same_artifact("https://claude.ai/code/artifact/ember-board-1?version=3")).to(equal(True))

    with it("should not name another artifact"):
        expect(self.address.names_same_artifact("https://claude.ai/artifact/ember-board-2")).to(equal(False))

    with it("should not name an artifact whose id only starts with its own"):
        expect(self.address.names_same_artifact("https://claude.ai/artifact/ember-board-10")).to(equal(False))

    with context("that is empty, as a file never published keeps it"):
        with it("should name no artifact, not even another empty address"):
            expect(ArtifactAddress("").names_same_artifact("")).to(equal(False))

    with context("recorded alone, as record_board keeps it"):
        with it("should be alone"):
            expect(self.address.is_alone).to(equal(True))

    with context("given with more text around it"):
        with it("should not be alone"):
            expect(ArtifactAddress("see https://claude.ai/artifact/x").is_alone).to(equal(False))
