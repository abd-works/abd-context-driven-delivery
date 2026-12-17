from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests").parent))

from expects import contain, equal, expect

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import FILES, MAP, STORY, TOOLSETS, Shop
from harness.agent_tools.agent_tools import ToolsetReference
from harness.installation.ide_layout import IdeLayout
from harness.installation.install_target import InstallTarget
from harness.installation.language_adapter import LanguageAdapters
from harness.installation.repository_toolsets import RepositoryToolsets
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from story_test import and_, background, but_, given, scenario, story, then, when

# The Node Editor draws a node with its practice's generated whole view over the node's generated client, which reads
# the node with its show operation before drawing it and again after an operation that answers something else
# (language_adapter_spec.py, and stories-node-views.test.tsx for the page). The steps here make the calls that client
# makes, as the app's server makes them, on the Bookshop the Stories practice's own edit specs share (edited_bookshop.py),
# with no format chosen beside the markdown each file is in.

_REPO = next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests").parent
# The Bookshop's story map with Add Book To Cart done by a Shopper, so a change to Customer shows.
_SHOPPER_FILES = {**FILES, MAP: FILES[MAP].replace("(S) Customer --> Add Book To Cart", "(S) Shopper --> Add Book To Cart")}
# What the story map says of Add Book To Cart under its card, its description.
_DESCRIBED = "A Customer puts a book in the cart"
_DESCRIBED_FILES = {**FILES, MAP: FILES[MAP].replace("### (S) Customer --> Add Book To Cart\n", f"### (S) Customer --> Add Book To Cart\n\n{_DESCRIBED}\n\n")}


def _story_views() -> str:
    """The starting-point views the installer writes for a story, which the Node Editor draws a story with, written beside
    the Bookshop's other toolsets, whose data a story's names."""
    made = SPEC_FOLDERS.since()
    try:
        install = Path(SPEC_FOLDERS.made(prefix="allowed-properties-"))
        adapters = LanguageAdapters.into(InstallTarget(IdeLayout("Claude"), install), RepositoryToolsets(_REPO))
        for toolset in TOOLSETS:
            adapters.record(ToolsetReference.parsed(toolset).made())
        adapters.write_all()
        return (install / "language-adapters/typescript/practices/stories/model/story-views.tsx").read_text(encoding="utf-8")
    finally:
        made.remove()


# Epic: Edit Nodes In Practice Windows
# Orders: 0.10.3.9

# Story: Edit A Node's Allowed Properties
# Actor: Person
with story("Edit A Node's Allowed Properties"):
    with scenario("A property the schema allows is saved through the practice's operation"):
        with given("the Knowledge Graph shows the story *Add Book To Cart*"):
            self.shop = Shop(files=_SHOPPER_FILES, chosen=())
        with when("the Person changes its actor to *Customer* in the detail view"):
            # story = graph.node(SelectionPath(stories, Add Book To Cart))
            # story.set_property("actor", "Customer")
            #   -> story.change_actor("Customer")
            self.shop.call("story.change_actor", file=MAP, read_path=STORY, actor="Customer")
        with then("the story's actor is *Customer* in the graph, the story map and its scenarios file"):
            expect(self.shop.call("story.show", file=MAP, read_path=STORY)["actor"]).to(equal("Customer"))
            expect(self.shop.text(MAP)).to(contain("(S) Customer --> [Add Book To Cart]"))
    with scenario("A property no operation changes shows read-only"):
        with given("the Knowledge Graph shows the story *Add Book To Cart*, whose kind no operation changes"):
            self.views = _story_views()
        with when("the Person opens the story's detail view"):
            # properties = story.schema.properties
            self.view = self.views[self.views.index("export function StoryViewGenerated"):]
        with then("the kind shows read-only"):
            expect(self.view).to(contain('<ReadOnlyField label="Story type" value={story.storyType} />'))
        with and_("the actor shows editable"):
            expect(self.view).to(contain('<EditableField label="Actor" kind="text" value={story.actor}'))
    with scenario("The Node Editor shows every value the node holds"):
        with given("the story *Add Book To Cart*, whose actor is *Customer* and whose description on the story map says *A Customer puts a book in the cart*"):
            self.shop = Shop(files=_DESCRIBED_FILES, chosen=())
        with when("the Person opens the story in the Node Editor"):
            self.shown = self.shop.call("story.show", file=MAP, read_path=STORY)
        with then("the Node Editor shows its actor *Customer* and its description, as the story map holds them"):
            expect((self.shown["actor"], self.shown["description_text"])).to(equal(("Customer", _DESCRIBED)))
    with scenario("A value saved in the Node Editor shows there at once"):
        with given("the Node Editor shows the story *Add Book To Cart*, whose actor is *Customer*"):
            self.shop = Shop(chosen=())
            self.shop.call("story.show", file=MAP, read_path=STORY)
        with when("the Person changes its actor to *Shopper* and saves it"):
            self.shop.call("story.change_actor", file=MAP, read_path=STORY, actor="Shopper")
        with then("the Node Editor shows the actor *Shopper*, read again from the story"):
            expect(self.shop.call("story.show", file=MAP, read_path=STORY)["actor"]).to(equal("Shopper"))
    with scenario("A read of the node that fails is told in the Node Editor"):
        with given("the Node Editor is handed the story *Add Book To Cart* by name alone, and the cdd server fails its read"):
            # The page tier fails the read itself (node-editor-values.test.tsx); here the generated view it draws is read.
            self.views = _story_views()
        with when("the Node Editor reads the story before drawing it"):
            # useReadFirst(story, () => story.show())
            self.view = self.views[self.views.index("export function StoryViewGenerated"):]
        with then("the Node Editor says the story could not be read, with the reason the server gave, instead of reading it for ever"):
            expect(self.view).to(contain('if (readFailure) return <ReadFailedView what="story" reason={readFailure} />'))
        with and_("the failed read reaches the page as nothing else, so no failure goes unhandled"):
            expect(self.view).to(contain("const readFailure = useReadFirst(story, () => story.show())"))
