"""A workspace story map reads scenario files once while attaching them."""

from pathlib import Path

from expects import be, contain, equal, expect, have_len
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownScenario, MarkdownStoryMap
from cdd_guidance.practices.stories.model.markdown.scenario_file import ScenarioFiles
from space.session.spec_support.spec_folders import SPEC_FOLDERS


def _stories(model):
    found = []

    def walk(epic):
        found.extend(epic.stories)
        for child in epic.epics:
            walk(child)

    for epic in model.epics:
        walk(epic)
    return found


with description("a markdown story map loaded from a workspace") as self:
    with context("that has several stories and one scenario file"):
        with before.each:
            self.made = SPEC_FOLDERS.since()
            self.folder = SPEC_FOLDERS.temporary()
            root = Path(self.folder.name)
            (root / "story-map.md").write_text(
                "\n".join(
                    [
                        "(E) Place Order",
                        "    (E) Submit Order",
                        "        (S) Customer --> Place Order",
                        "        (S) Customer --> Cancel Order",
                        "        (S) Customer --> Refund Order",
                        "",
                    ]
                ),
                encoding="utf-8",
            )
            # The scenarios file sits in the folders of the epic and sub-epic that hold its story, so its story is the
            # map's by its path.
            stories = root / "story_tests" / "place-order" / "submit-order"
            stories.mkdir(parents=True)
            (stories / "place_order_story.test.md").write_text(
                "\n".join(
                    [
                        "## Story: Place Order",
                        "",
                        "### Scenario: Happy path",
                        "*Given* a ++[cart](domain-model.md#cart)++",
                        "*When* the customer checks out",
                        "*Then* the order is placed",
                        "",
                    ]
                ),
                encoding="utf-8",
            )
            self.root = root

        with after.each:
            made = getattr(self, "made", None)
            if made is not None:
                made.remove()

        with it("should attach the scenario to the story it names"):
            loaded = MarkdownStoryMap().read_folder(self.root, self.root)
            named = {story.name: story for story in _stories(loaded)}
            expect(named["Place Order"].scenarios[0].name).to(equal("Happy path"))

        with it("should keep on each step the line it was read from, links and all, through the story's copy of it"):
            loaded = MarkdownStoryMap().read_folder(self.root, self.root)
            named = {story.name: story for story in _stories(loaded)}
            expect(named["Place Order"].scenarios[0].steps[0].line_as_read()).to(equal("*Given* a ++[cart](domain-model.md#cart)++\n"))

        with it("should read scenario files once for every story"):
            calls = []
            original = ScenarioFiles.sections

            def counting(files, *args, **kwargs):
                calls.append(files.root)
                return original(files, *args, **kwargs)

            ScenarioFiles.sections = counting
            try:
                MarkdownStoryMap().read_folder(self.root, self.root)
            finally:
                ScenarioFiles.sections = original
            expect(calls).to(have_len(1))

        with it("should report each scenario file while reading"):
            reported = []
            MarkdownStoryMap().read_folder(self.root, self.root, reported.append)
            expect(reported).to(contain("story_tests/place-order/submit-order/place_order_story.test.md"))

        with it("should give the story the scenario file's section names a scenario its story as its parent"):
            loaded = MarkdownStoryMap().read_folder(self.root, self.root)
            named = {story.name: story for story in _stories(loaded)}
            expect(named["Place Order"].scenarios[0].parent).to(be(named["Place Order"]))

    with context("whose stories are written as headings"):
        with before.each:
            self.made = SPEC_FOLDERS.since()
            self.folder = SPEC_FOLDERS.temporary()
            root = Path(self.folder.name)
            (root / "story-map.md").write_text(
                "\n".join(["# Shop", "", "## Checkout", "", "### Pay By Card", "", "## Story: Refund Order", ""]),
                encoding="utf-8",
            )
            loaded = MarkdownStoryMap().read_folder(root, root)
            self.named = {story.name: story for story in _stories(loaded)}
            self.loaded = loaded

        with after.each:
            made = getattr(self, "made", None)
            if made is not None:
                made.remove()

        with it("should give the epic the line it was read on"):
            expect((self.loaded.epics[0].source.file, self.loaded.epics[0].source.start_line)).to(equal(("story-map.md", 1)))

        with it("should give the sub-epic the line it was read on"):
            expect((self.loaded.epics[0].epics[0].source.file, self.loaded.epics[0].epics[0].source.start_line)).to(equal(("story-map.md", 3)))

        with it("should give a story written as a heading under a sub-epic the line it was read on"):
            expect((self.named["Pay By Card"].source.file, self.named["Pay By Card"].source.start_line)).to(equal(("story-map.md", 5)))

        with it("should give a story written as a Story heading the line it was read on"):
            expect((self.named["Refund Order"].source.file, self.named["Refund Order"].source.start_line)).to(equal(("story-map.md", 7)))

        # One location type for a node: the one the graph keeps, so a node keeps it when the graph adds it.
        with it("should name each place it read with the graph's Source"):
            from harness.graph.graph import Source

            expect({type(node.source) for node in [*self.loaded.epics, *self.named.values()]}).to(equal({Source}))

    with context("whose thin slicing sits only in a folder a scan never enters"):
        with before.each:
            self.made = SPEC_FOLDERS.since()
            self.folder = SPEC_FOLDERS.temporary()
            root = Path(self.folder.name)
            (root / "story-map.md").write_text("(E) Shop\n    (S) Customer --> Pay By Card\n", encoding="utf-8")
            vendored = root / "node_modules" / "kit"
            vendored.mkdir(parents=True)
            (vendored / "thin-slicing.md").write_text(
                "### Increment 1: Pay\n**Stories:**\n- Pay By Card\n", encoding="utf-8"
            )
            self.loaded = MarkdownStoryMap().read_folder(root, root)

        with after.each:
            made = getattr(self, "made", None)
            if made is not None:
                made.remove()

        with it("should read no increments"):
            expect(self.loaded.increments).to(have_len(0))

    with context("whose thin slicing names its stories"):
        with before.each:
            self.made = SPEC_FOLDERS.since()
            self.folder = SPEC_FOLDERS.temporary()
            root = Path(self.folder.name)
            (root / "story-map.md").write_text("(E) Shop\n    (S) Customer --> Pay By Card\n", encoding="utf-8")
            (root / "thin-slicing.md").write_text(
                "### Increment 1: Pay\n**Stories:**\n- Pay By Card\n- Refund Order\n", encoding="utf-8"
            )
            self.loaded = MarkdownStoryMap().read_folder(root, root)

        with after.each:
            made = getattr(self, "made", None)
            if made is not None:
                made.remove()

        with it("should deliver the map's own story each name gives"):
            expect(self.loaded.increments[0].stories[0]).to(be(_stories(self.loaded)[0]))

        with it("should leave out a name the map has no story for"):
            expect(self.loaded.increments[0].stories).to(have_len(1))
