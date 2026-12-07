"""The identities given to the parts of a story file that carries none, kept until an edit saves them in the file."""

import tempfile
from pathlib import Path

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.stories.model.opened_story_map import UnsavedIdentities
from cdd_guidance.practices.stories.model.story_map import Epic


with description("the identities given to the parts of a story file that carries none"):
    # Card 167f0af41d40: a repin restarted the server between the Story UI showing a map and its + adding a story.
    with context("given again by a server started since the parts were shown"):
        with before.all:
            self.home = Path(tempfile.mkdtemp())
            self.file = Path("C:/project/.context/increments/checkout/story-map.md")
            self.shown = Epic("Synchronize Across UIs", 1)
            UnsavedIdentities(self.home).give(self.file, [self.shown])
            self.again = Epic("Synchronize Across UIs", 1)
            UnsavedIdentities(self.home).give(self.file, [self.again])

        with it("should give each part the identity it was shown with before"):
            expect(self.again.identity).to(equal(self.shown.identity))

    with context("forgotten once an edit saved them in the file"):
        with before.all:
            self.home = Path(tempfile.mkdtemp())
            self.file = Path("C:/project/.context/story-map.md")
            self.shown = Epic("Check Out", 1)
            UnsavedIdentities(self.home).give(self.file, [self.shown])
            UnsavedIdentities(self.home).forget(self.file)
            self.again = Epic("Check Out", 1)
            UnsavedIdentities(self.home).give(self.file, [self.again])

        with it("should give a part shown after that a new identity"):
            expect(self.again.identity).not_to(equal(self.shown.identity))
