"""An edit of a story map merged into a file that does not read back exactly as its format writes it: the lines the
edit changes are written where the file holds them, and every line the file holds otherwise stays as it is."""

from expects import equal, expect
from mamba import context, description, it

from cdd_guidance.practices.stories.model.merged_line_edits import MergedLineEdits

_EPIC = "# (E) Check Out <!-- id:ep-aaaaaa -->\n"
_PAY = "## (S) Shopper --> Pay For Order <!-- id:st-bbbbbb -->\n"
_CANCEL = "## (S) Shopper --> Cancel Order <!-- id:st-cccccc -->\n"
_SHIP = "## (E) Ship Order <!-- id:ep-dddddd -->\n"
_PACK = "### (S) Packer --> Pack Order <!-- id:st-eeeeee -->\n"

# The format writes the epic's stories before its sub-epic; the person's file holds them after it.
_BEFORE = _EPIC + "\n" + _PAY + "\n" + _CANCEL + "\n" + _SHIP + "\n" + _PACK
_FILE = (_EPIC + "\n" + _SHIP + "\n" + _PACK + "\n" + _PAY + "\n" + _CANCEL).replace("\n", "\r\n")


with description("an edit of a story map merged into a file that does not read back as its format writes it"):
    with context("that moves a story among lines the file holds as the format writes them"):
        with it("should move the story in the file, keeping the lines the file holds otherwise and their endings"):
            moved = _EPIC + "\n" + _CANCEL + "\n" + _PAY + "\n" + _SHIP + "\n" + _PACK
            expect(MergedLineEdits(_BEFORE, moved).applied_to(_FILE)).to(equal((_EPIC + "\n" + _SHIP + "\n" + _PACK + "\n" + _CANCEL + "\n" + _PAY).replace("\n", "\r\n")))

    with context("that removes a story"):
        with it("should take the story's lines out of the file, keeping the rest"):
            removed = _EPIC + "\n" + _PAY + "\n" + _SHIP + "\n" + _PACK
            expect(MergedLineEdits(_BEFORE, removed).applied_to(_FILE)).to(equal((_EPIC + "\n" + _SHIP + "\n" + _PACK + "\n" + _PAY).replace("\n", "\r\n")))

    with context("that adds a story under a sub-epic"):
        with it("should add the story's line after the line the file holds before it, wherever the file holds that line"):
            added = _BEFORE + "\n### (S) Packer --> Weigh Parcel\n"
            weighed = _EPIC + "\n" + _SHIP + "\n" + _PACK + "\n### (S) Packer --> Weigh Parcel\n\n" + _PAY + "\n" + _CANCEL
            expect(MergedLineEdits(_BEFORE, added).applied_to(_FILE)).to(equal(weighed.replace("\n", "\r\n")))

    with context("that changes a line the file holds otherwise"):
        with it("should answer none, so the save is refused rather than write over the person's line"):
            before = _EPIC + "Words the format writes.\n"
            after = _EPIC + "Other words.\n"
            expect(MergedLineEdits(before, after).applied_to(_EPIC + "Words a person wrote.\n")).to(equal(None))

    with context("that adds a story to an increment whose list another edit added a story to since"):
        with it("should keep both stories in the list"):
            shown = "### Increment 1: Pay <!-- id:in-aaaaaa -->\n\n- *Pay For Order*\n\n### Increment 2: Ship\n"
            edited = "### Increment 1: Pay <!-- id:in-aaaaaa -->\n\n- *Pay For Order*\n- *Cancel Order*\n\n### Increment 2: Ship\n"
            saved_since = "### Increment 1: Pay <!-- id:in-aaaaaa -->\n\n- *Refund Order*\n- *Pay For Order*\n\n### Increment 2: Ship\n"
            both = "### Increment 1: Pay <!-- id:in-aaaaaa -->\n\n- *Refund Order*\n- *Pay For Order*\n- *Cancel Order*\n\n### Increment 2: Ship\n"
            expect(MergedLineEdits(shown, edited).applied_to(saved_since)).to(equal(both))
