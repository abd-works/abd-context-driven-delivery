"""BDD spec for Stories generator - fidelity defaults, transform, contexts."""

import sys
from pathlib import Path, PurePosixPath

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
for _cat in ("cdd_guidance/practices", "tools"):
    _p = str(_REPO_ROOT / _cat)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from expects import be, be_true, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.stories import Stories
from harness.guidance.practice_formats import RenderRequest, Rendered
from harness.markdown.format import Format
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from harness.agent_tools.agent_tools import AgentInstructions
from harness.installation.ide_layout import IdeLayout
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_SAMPLE_MARKDOWN = """\
(E) Manage Customer Orders
    (E) Place New Order
        (S) Customer --> Browse Product Catalog
        (S) Customer --> Add Item To Cart
"""


def _paths_worked_out(read) -> int:
    """How many times a story node's path is worked out while read runs."""
    from cdd_guidance.practices.stories.model.story_map import StoryNode

    worked_out = StoryNode.path_by
    calls = [0]

    def counting(node, *args, **kwargs):
        calls[0] += 1
        return worked_out(node, *args, **kwargs)

    StoryNode.path_by = counting
    try:
        read()
    finally:
        StoryNode.path_by = worked_out
    return calls[0]


def _expanded(stories, action_name):
    func = getattr(type(stories), action_name)
    body = AgentInstructions.for_callable(func, stories)
    return "\n".join(body.prompt)


with description("Stories"):
    with context("with its defaults"):
        with before.each:
            self.stories = Stories()

        with it("should default format to markdown"):
            expect(self.stories.format).to(equal("markdown"))

        with it("should select story_map"):
            expect(self.stories.fidelities.current.name).to(equal("story_map"))

    with context("that is constructed with fidelity story_map"):
        with before.each:
            self.stories = Stories(fidelity="story_map")

        with it("should default format to markdown"):
            expect(self.stories.format).to(equal("markdown"))

        with it("should retain fidelity story_map"):
            expect(self.stories.fidelities.current.name).to(equal("story_map"))

    with context("that is constructed with fidelity scenarios"):
        with before.each:
            self.stories = Stories(fidelity="scenarios")

        with it("should work in markdown, its current group"):
            expect(self.stories.format).to(equal("markdown"))

        with it("should retain fidelity scenarios"):
            expect(self.stories.fidelities.current.name).to(equal("scenarios"))

        # Generate tells the agent to save story tests at the declared path, so a file saved there below its story map
        # must be one validate reads back onto its Story, or every generated test goes unchecked.
        with context("with a story test saved at its declared Python path below the story map"):
            with before.each:

                self.root = Path(SPEC_FOLDERS.made(prefix="story-layout-"))
                (self.root / "story-map.md").write_text("# (E) Move Work On Board\n\n## (E) Display Board\n\n### (S) Person --> Open Board\n", encoding="utf-8")
                names = {"{epic}": "move-work-on-board", "{sub-epic}": "display-board", "{story}": "open-board", "{story_snake}": "open_board"}
                self.filled = self.stories.fidelities.current.outputs["python"][0]
                for name, value in names.items():
                    self.filled = self.filled.replace(name, value)
                story_test = self.root / self.filled
                story_test.parent.mkdir(parents=True)
                story_test.write_text('with story("Open Board"):\n    with scenario("Open it"):\n        with given("a board"):\n            pass\n', encoding="utf-8")
                self.model = Stories().story_files(self.root).story_map_of([story_test])

            with after.each:
                import shutil

                shutil.rmtree(self.root, ignore_errors=True)

            with it("should sit in story_tests, in epic, sub-epic, and story folders"):
                expect(self.filled).to(equal("story_tests/move-work-on-board/display-board/open-board/open_board_story.test.py"))

            with it("should give its scenarios to the Story of the same name on the map"):
                expect([len(story.scenarios) for story in self.model.descendants.stories()]).to(equal([1]))

        # Code goes straight in the root and documents in the root's .context, so the map a story test belongs to is
        # in .context, beside the folders that hold the story tests rather than above them.
        with context("with a story test at its declared Python path and the story map at its declared path"):
            with before.each:

                self.root = Path(SPEC_FOLDERS.made(prefix="story-layout-"))
                story_map = self.root / Stories(fidelity="story_map").fidelities.current.outputs["markdown"]
                story_map.parent.mkdir(parents=True)
                story_map.write_text("# (E) Move Work On Board\n\n## (E) Display Board\n\n### (S) Person --> Open Board\n", encoding="utf-8")
                story_test = self.root / "story_tests" / "move-work-on-board" / "display-board" / "open-board" / "open_board_story.test.py"
                story_test.parent.mkdir(parents=True)
                story_test.write_text('with story("Open Board"):\n    with scenario("Open it"):\n        with given("a board"):\n            pass\n', encoding="utf-8")
                self.model = Stories().story_files(self.root).story_map_of([story_test])

            with after.each:
                import shutil

                shutil.rmtree(self.root, ignore_errors=True)

            with it("should give its scenarios to the Story of the same name on the map in the root's .context"):
                expect([len(story.scenarios) for story in self.model.descendants.stories()]).to(equal([1]))

        # A story test is validated alone, without its map among the paths. Its story's place is the one the map gives
        # it, so a rule that counts a sub-epic's stories counts the map's, not the one story whose test was named.
        with context("with a story test under story_tests read without the story map it names, whose sub-epic holds two stories"):
            with before.each:

                self.root = Path(SPEC_FOLDERS.made(prefix="story-layout-"))
                story_map = self.root / ".context" / "story-map.md"
                story_map.parent.mkdir(parents=True)
                story_map.write_text(
                    "# (E) Move Work On Board\n\n## (E) Display Board\n\n### (S) Person --> Open Board\n### (S) Person --> Close Board\n\n"
                    "# (E) Fulfil Order\n\n### (S) Clerk --> Pack Order\n### (S) Clerk --> Ship Order\n",
                    encoding="utf-8",
                )
                story_test = self.root / "story_tests" / "move-work-on-board" / "display-board" / "open-board" / "open_board_story.test.py"
                story_test.parent.mkdir(parents=True)
                story_test.write_text(
                    "# Map: ../../../../.context/story-map.md#s-person----open-board\n"
                    'with story("Open Board"):\n    with scenario("Open it"):\n        with given("a board"):\n            pass\n',
                    encoding="utf-8",
                )
                flat_test = self.root / "story_tests" / "fulfil-order" / "pack-order" / "pack_order_story.test.py"
                flat_test.parent.mkdir(parents=True)
                flat_test.write_text('with story("Pack Order"):\n    with scenario("Pack it"):\n        with given("an order"):\n            pass\n', encoding="utf-8")
                self.model = Stories().story_files(self.root).story_map_of([story_test, flat_test])

            with after.each:
                import shutil

                shutil.rmtree(self.root, ignore_errors=True)

            with it("should hold the sub-epic with both stories the map gives it"):
                expect([story.name for story in self.model.epics[0].epics[0].stories]).to(equal(["Open Board", "Close Board"]))

            with it("should hold a flat epic with no sub-epic of its own name"):
                expect([sub.name for sub in self.model.epics[1].epics]).to(equal([]))

            with it("should give the story test's scenarios to the map's Story"):
                expect([scenario.name for scenario in self.model.epics[0].epics[0].stories[0].scenarios]).to(equal(["Open it"]))

        # The MCP host serves every project from its own folder, so the paths a call names are read from the project
        # of the session the practice works in, and each node names its file from there.
        with context("that reads a story map named from its session's project, which the host does not run in"):
            # The map is read once; the examples only look at what was read.
            with before.all:

                from space.session import Session, Sessions

                self.root = Path(SPEC_FOLDERS.made(prefix="story-project-"))
                story_map = self.root / "tests" / "story-map.md"
                story_map.parent.mkdir(parents=True)
                story_map.write_text("# (E) Move Work On Board\n\n## (E) Display Board\n\n### (S) Person --> Open Board\n", encoding="utf-8")
                stories = Stories(fidelity="scenarios")
                stories.work_in(Sessions(self.root).named("main").practices["stories"])
                self.model = RenderRequest.from_files(stories.fidelities.current, "drawio", ["tests/story-map.md"], "markdown").drawn

            with after.all:
                import shutil

                shutil.rmtree(self.root, ignore_errors=True)

            with it("should read the stories on that project's map"):
                expect([story.name for story in self.model.descendants.stories()]).to(equal(["Open Board"]))

            with it("should link each story to its entry in that project's map"):
                expect([story.node_links.entry.path.resolve() for story in self.model.descendants.stories()]).to(equal([(self.root / "tests" / "story-map.md").resolve()]))

        # Card f872a04f3ef5: each story test's stories were looked for by comparing every story of the map with them, the
        # map's paths worked out again for each story test, 6 s and more of a whole read of this repository's story tests.
        with context("with several story tests under story_tests read with the story map their stories are on"):
            with before.all:
                self.root = Path(SPEC_FOLDERS.made(prefix="story-paths-"))
                names = ["Open Board", "Close Board", "Move Card", "Drop Card", "Pin Card", "Find Card"]
                story_map = self.root / ".context" / "story-map.md"
                story_map.parent.mkdir(parents=True)
                story_map.write_text("# (E) Move Work On Board\n\n## (E) Display Board\n\n" + "".join(f"### (S) Person --> {name}\n" for name in names), encoding="utf-8")
                tests = []
                for name in names:
                    slug = name.lower().replace(" ", "-")
                    test = self.root / "story_tests" / "move-work-on-board" / "display-board" / slug / f"{slug.replace('-', '_')}_story.test.py"
                    test.parent.mkdir(parents=True)
                    test.write_text(f'with story("{name}"):\n    with scenario("Do it"):\n        with given("a board"):\n            pass\n', encoding="utf-8")
                    tests.append(test)
                self.paths_worked_out = [_paths_worked_out(lambda: Stories().story_files(self.root).story_map_of(tests[:count])) for count in (1, len(tests))]

            with after.all:
                import shutil

                shutil.rmtree(self.root, ignore_errors=True)

            with it("should work out the paths of the map's stories no more often for six story tests than for one"):
                expect(self.paths_worked_out[1]).to(equal(self.paths_worked_out[0]))

    # A module imported under two names loads twice, and an object made by one copy fails isinstance against the other.
    with context("that renders through a format adapter"):
        with it("should use the same adapter class the story model package defines"):
            from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap

            expect(Stories().formats.adapter_class("markdown")).to(equal(MarkdownStoryMap))

    with context("that is constructed with fidelity acceptance_tests"):
        with it("should default format to python"):
            expect(Stories(fidelity="acceptance_tests").format).to(equal("python"))

    with context("that is constructed with an unsupported fidelity"):
        with it("should raise ValueError"):
            expect(lambda: Stories(fidelity="not-a-fidelity")).to(raise_error(ValueError))

        with it("should raise ValueError for unknown names"):
            expect(lambda: Stories(fidelity="nope")).to(raise_error(ValueError))

    with context("that is constructed with an unsupported format"):
        with it("should raise ValueError"):
            expect(lambda: Stories(fidelity="story_map", format="yaml")).to(
                raise_error(ValueError)
            )

    with context("that provides a CleanEngineering companion"):
        with it("should hold the code fidelity of its own set's Clean Engineering as the companion"):
            stories = PRACTICE_CATALOGUE.create("stories", fidelity="acceptance_tests", format="typescript")
            expect(stories.fidelities.current.clean_engineering).to(be(stories.working_set.companion.fidelities["code"]))

        with it("should join the companion's instructions to its own while it works in a code format"):
            stories = PRACTICE_CATALOGUE.create("stories", fidelity="acceptance_tests", format="typescript")
            expect(stories.fidelities.current.companion_instructions).to(contain("Write working production code"))

        with it("should leave the companion in its own format while it writes TypeScript"):
            stories = PRACTICE_CATALOGUE.create("stories", fidelity="acceptance_tests", format="typescript")
            expect(stories.fidelities.current.clean_engineering.format).to(equal("python"))

        with it("should leave the companion's own practice in its own format"):
            stories = PRACTICE_CATALOGUE.create("stories", fidelity="acceptance_tests", format="typescript")
            companion = stories.fidelities.current.clean_engineering
            expect(companion.practice_guidance.format).not_to(equal("typescript"))

        with it("should fall back to CE's own default for a non-code format"):
            stories = PRACTICE_CATALOGUE.create("stories", fidelity="acceptance_tests", format="markdown")
            companion = stories.fidelities.current.clean_engineering
            expect(companion.own_format).to(equal("python"))

        with it("should have no companion when made apart from any set"):
            expect(Stories(fidelity="acceptance_tests").fidelities.current.clean_engineering).to(equal(None))

    with context("that does not own kit lifecycle actions"):
        with it("should not expose generate, validate, satisfy, repair, grill, sketch, or iterate"):
            practice = Stories()
            for name in (
                "generate",
                "validate",
                "satisfy",
                "repair",
                "grill",
                "sketch",
                "iterate",
            ):
                expect(name in practice.tools).to(equal(False))

    with context("whose instructions action is expanded"):
        with it("should name `{story_snake}_story.test.md` at scenarios"):
            prose = _expanded(Stories(fidelity="scenarios"), "instructions")
            expect("_story.test.md" in prose).to(be_true)

        with it("should name `{story_snake}_story.test.py` at acceptance_tests"):
            prose = _expanded(Stories(fidelity="acceptance_tests"), "instructions")
            expect("_story.test.py" in prose).to(be_true)

        with it("should tell the agent to use Scaffold under story_map for names only"):
            prose = _expanded(Stories(fidelity="story_map"), "instructions")
            expect("names only" in prose).to(be_true)
            expect("When scaffolding only" in Stories(fidelity="story_map").scoped_markdown).to(be_true)
            expect("Stop reading this skill when scaffolding" in Stories(fidelity="story_map").scoped_markdown).to(be_true)
            expect("#### Scaffold" in Stories(fidelity="story_map").scoped_markdown).to(be_true)

        with it("should include the Clean Engineering companion's instructions"):
            prose = _expanded(PRACTICE_CATALOGUE.create("stories", fidelity="acceptance_tests"), "instructions")
            expect("Write working production code" in prose).to(be_true)

        with it("should NOT inline CleanEngineering generate instructions"):
            prose = _expanded(Stories(), "instructions")
            expect("Deepen OO design" in prose).to(equal(False))

        with it("should include the stories schema with the practice instructions"):
            stories = Stories()
            expect(stories.instructions).to(contain("storyNode:"))
            expect(stories.instructions).to(contain("conforms to this schema"))

        with it("should include the stories schema in the practice skill"):

            from harness.installation.files import SkillInstallation
            from harness.installation.repository_toolsets import RepositoryToolsets
            from harness.installation.install_target import InstallTarget

            stories = Stories()
            tool = stories.tools["instructions"]
            with SPEC_FOLDERS.temporary() as tmp:
                SkillInstallation.into(InstallTarget(IdeLayout("Cursor"), tmp), RepositoryToolsets(_REPO_ROOT)).write(tool)
                text = next(Path(tmp).rglob("SKILL.md")).read_text(encoding="utf-8")
            expect(text).to(contain("storyNode:"))
            expect(text).to(contain("conforms to this schema"))

    with context("whose transform tool converts markdown to python"):
        with before.each:
            self.stories = Stories(fidelity="story_map")
            self.result = self.stories.render(
                format="python",
                content=_SAMPLE_MARKDOWN,
                source="markdown",
            )

        with it("should return a dict"):
            expect(isinstance(self.result, Rendered)).to(be_true)

        with it("should set format to python"):
            expect(self.result.format).to(equal("python"))

        with it("should set content to a dict of path->file text"):
            expect(isinstance(self.result.content, dict)).to(be_true)
            expect(len(self.result.content) > 0).to(be_true)
            for path, text in self.result.content.items():
                expect(isinstance(path, str)).to(be_true)
                expect(isinstance(text, str)).to(be_true)

    with context("whose transform tool converts markdown to typescript"):
        with before.each:

            self.tempdir = SPEC_FOLDERS.temporary()
            from space.session import Session, Sessions

            self.stories = Stories(fidelity="scenarios")
            self.stories.work_in(Sessions(self.tempdir.name).named("main").practices["stories"])
            self.result = self.stories.render(
                format="typescript",
                content=_SAMPLE_MARKDOWN,
                source="markdown",
            )

        with after.each:
            self.tempdir.cleanup()

        with it("should write code under the project's story_tests, where the fidelity declares it"):
            paths = self.result.content
            expect(all(p.startswith("story_tests/") for p in paths)).to(be_true)
            expect("story_tests/story-test.ts" in paths).to(be_true)

    with context("whose transform tool writes typescript under tests"):
        with before.each:
            self.stories = Stories(fidelity="scenarios")
            self.result = self.stories.render(
                format="typescript",
                content=_SAMPLE_MARKDOWN,
                source="markdown",
            )

        with it("should emit files under story_tests/"):
            paths = self.result.content
            expect(all(p.startswith("story_tests/") for p in paths)).to(be_true)
            expect("story_tests/story-test.ts" in paths).to(be_true)

    with context("whose contexts section is expanded at story_map"):
        with before.each:
            self.stories = Stories(fidelity="story_map")
            self.contexts = self.stories.scoped_markdown

        with it("should return non-empty prose"):
            expect(len(self.contexts) > 0).to(be_true)

        with it("should include Shared rules and the story_map heading"):
            expect("## Shared rules" in self.contexts).to(be_true)
            expect("### story_map" in self.contexts).to(be_true)
            expect("#### Scaffold" in self.contexts).to(be_true)

        with it("should include the verb-noun-format rule slug"):
            expect("verb-noun-format" in self.contexts).to(be_true)

        with it("should omit other fidelity headings"):
            expect("### scenarios" in self.contexts).to(equal(False))
            expect("### acceptance_tests" in self.contexts).to(equal(False))

        with it("should omit scenario-only rule slugs"):
            expect("gwt-steps-trace-to-domain-operations" in self.contexts).to(equal(False))
            expect("behavioral-observable-outcomes" in self.contexts).to(equal(False))

    with context("whose contexts section is expanded at scenarios"):
        with before.each:
            self.stories = Stories(fidelity="scenarios")
            self.contexts = self.stories.scoped_markdown

        with it("should include the gwt-steps-trace-to-domain-operations rule slug"):
            expect("gwt-steps-trace-to-domain-operations" in self.contexts).to(be_true)

        with it("should not include the retired behavioral-observable-outcomes slug"):
            expect("behavioral-observable-outcomes" in self.contexts).to(equal(False))

        with it("should include the and-chaining rule slug"):
            expect("and-chaining" in self.contexts).to(be_true)

        with it("should include the when-holds-the-operation rule slug"):
            expect("when-holds-the-operation" in self.contexts).to(be_true)

        with it("should include the given-only-what-the-system-checks rule slug"):
            expect("given-only-what-the-system-checks" in self.contexts).to(be_true)

        with it("should include the seed-prior-story-as-given rule slug"):
            expect("seed-prior-story-as-given" in self.contexts).to(be_true)

        with it("should not include extract-assertion-helper at scenarios fidelity"):
            expect("extract-assertion-helper" in self.contexts).to(equal(False))

        with it("should not include shared-example-fixtures at scenarios fidelity"):
            expect("shared-example-fixtures" in self.contexts).to(equal(False))

        with it("should not include infrastructure-in-lifecycle-hooks at scenarios fidelity"):
            expect("infrastructure-in-lifecycle-hooks" in self.contexts).to(equal(False))

        with it("should omit the story_map heading"):
            expect("### story_map" in self.contexts).to(equal(False))

    with context("whose contexts section is expanded at acceptance_tests"):
        with before.each:
            self.stories = Stories(fidelity="acceptance_tests")
            self.contexts = self.stories.scoped_markdown

        with it("should reference scenarios rules via deployed skill notation"):
            expect("@stories" in self.contexts).to(be_true)
            expect("#scenarios" in self.contexts).to(be_true)
            expect("\u00a7 Rules" in self.contexts).to(be_true)

        with it("should include acceptance_tests-only rule slugs"):
            expect("shared-example-fixtures" in self.contexts).to(be_true)
            expect("extract-assertion-helper" in self.contexts).to(be_true)
            expect("infrastructure-in-lifecycle-hooks" in self.contexts).to(be_true)

        with it("should not duplicate scenarios rule slugs as same-rule bullets"):
            expect("same rule as **scenarios**" in self.contexts).to(equal(False))

        with it("should omit the scenarios heading"):
            expect("### scenarios" in self.contexts).to(equal(False))

    with context("whose examples section is expanded at markdown"):
        with it("should omit python example files"):
            text = Stories(fidelity="story_map", format="markdown").examples().expand()
            expect("/py/" in text).to(equal(False))
            expect("/md/" in text).to(be_true)

        with it("should keep story-map and omit scenario examples"):
            text = Stories(fidelity="story_map", format="markdown").examples().expand()
            expect("story-map.md" in text).to(be_true)
            expect("thin-slice.md" in text).to(equal(False))
            expect("scenario-main-flow.md" in text).to(equal(False))
            expect("scenario-template.md" in text).to(equal(False))

    with context("whose templates section is expanded at story_map markdown"):
        with before.each:
            self.templates = Stories(fidelity="story_map", format="markdown").templates

        with it("should inline the markdown story-map template only"):
            expect("Story Map" in self.templates).to(be_true)
            expect("Thin slicing" in self.templates).to(equal(False))
            expect("## Thin slices" in self.templates).to(equal(False))
            expect("story-context.md" in self.templates).to(equal(False))

        with it("should omit scenario templates, sketch, and other-format story classes"):
            expect("scenario-template" in self.templates).to(equal(False))
            expect("scenario-inline" in self.templates).to(equal(False))
            expect("scenario-main-flow" in self.templates).to(equal(False))
            expect("scenario-outline" in self.templates).to(equal(False))
            expect("Stories sketch — match active fidelity" in self.templates).to(
                equal(False)
            )
            expect("StoryVerbNoun" in self.templates).to(equal(False))
            expect("_story.ts" in self.templates).to(equal(False))
            expect("_story.py" in self.templates).to(equal(False))

    with context("whose templates section is expanded at story_map markdown"):
        with it("should inline story-map template only"):
            templates = Stories(fidelity="story_map", format="markdown").templates
            expect("Story Map" in templates).to(be_true)
            expect("Thin slicing" in templates).to(equal(False))
            expect("thin-slice.md" in templates).to(equal(False))

    with context("whose templates section is expanded at scenarios python"):
        with before.each:
            self.templates = Stories(fidelity="scenarios", format="python").templates

        with it("should inline the flat scenario-template without helpers"):
            expect("Scenario template" in self.templates).to(be_true)
            expect("class StoryNodeTransformer" in self.templates).to(equal(False))
            expect("copy once per tests/ tree if missing" in self.templates).to(be_true)
            expect("templates/py/story_test.py" in self.templates).to(be_true)
            expect('with story("' in self.templates).to(be_true)
            expect("def story(" in self.templates).to(equal(False))
            expect("from story_test import" in self.templates).to(be_true)
            expect("with background.each" in self.templates).to(be_true)
            expect("with background()" in self.templates).to(equal(False))
            expect("with scenario(" in self.templates).to(be_true)
            expect("with before.all" in self.templates).to(be_true)
            expect("with after.all" in self.templates).to(be_true)
            expect("with given(" in self.templates).to(be_true)
            expect("with when(" in self.templates).to(be_true)
            expect("with then(" in self.templates).to(be_true)
            expect("with and_(" in self.templates).to(be_true)
            expect("raise NotImplementedError  # test code goes here" in self.templates).to(be_true)
            expect("from expects import" in self.templates).to(equal(False))
            expect("self.{app_camel}" in self.templates).to(equal(False))
            expect("{primary_when_operation}" in self.templates).to(equal(False))
            expect("def primary_when" in self.templates).to(equal(False))
            expect(").and_(" in self.templates).to(equal(False))
            expect("lambda" in self.templates).to(equal(False))
            expect("@story" in self.templates).to(equal(False))
            expect("@background" in self.templates).to(equal(False))
            expect("@scenario" in self.templates).to(equal(False))
            expect("_primary_when" in self.templates).to(equal(False))
            expect("_invalid_input" in self.templates).to(equal(False))
            expect("from givens import" in self.templates).to(equal(False))
            expect("from whens import" in self.templates).to(equal(False))
            expect('from "./givens"' in self.templates).to(equal(False))
            expect('from "./whens"' in self.templates).to(equal(False))
            expect("artifacts-mirror-story-hierarchy" in self.templates).to(be_true)
            expect("_test_helper.py" in self.templates).to(equal(False))
            expect("_test_helper.ts" in self.templates).to(equal(False))
            expect("Protocol" in self.templates).to(equal(False))
            expect("scenario-inline.md" in self.templates).to(equal(False))
            expect("scenario-main-flow.md" in self.templates).to(equal(False))
            expect("scenario-outline.md" in self.templates).to(equal(False))
            expect("scenario-template.md" in self.templates).to(equal(False))

    with context("whose templates section is expanded at scenarios markdown"):
        with before.each:
            self.templates = Stories(fidelity="scenarios", format="markdown").templates

        with it("should inline the scenarios markdown template"):
            expect("Scenario Outline" in self.templates).to(be_true)
            expect("inline scenarios" in self.templates).to(be_true)
            expect("scenario-inline.md" in self.templates).to(equal(False))
            expect("scenario-main-flow.md" in self.templates).to(equal(False))
            expect("scenario-outline.md" in self.templates).to(equal(False))

    with context("whose templates section is expanded at scenarios typescript"):
        with it("should inline sign-up-style scenario-template.ts"):
            text = Stories(fidelity="scenarios", format="typescript").templates
            expect("Scenario template" in text).to(be_true)
            expect("templates/ts/story-test.ts" in text).to(be_true)
            expect("export function story" in text).to(equal(False))
            expect("copy once per tests/ tree if missing" in text).to(be_true)
            expect("tests/story-test.ts" in text).to(be_true)
            expect("export function background" in text).to(equal(False))
            expect("Path naming" in text).to(be_true)
            expect("background(({ given })" in text).to(be_true)
            expect("beforeAll" in text).to(be_true)
            expect("afterAll" in text).to(be_true)
            expect(".and(" in text).to(be_true)
            expect("// test code goes here" in text).to(be_true)
            expect("expect(" in text).to(equal(False))
            expect("{primary_when_operation}" in text).to(equal(False))
            expect('from "../../domain/' in text).to(equal(False))
            expect('from "vitest"' in text).to(be_true)
            expect('from "./givens"' in text).to(equal(False))
            expect('from "./whens"' in text).to(equal(False))
            expect("_test_helper.ts" in text).to(equal(False))
            expect("_test_helper.py" in text).to(equal(False))


with description("a Python story test file"):
    with context("that starts with a future import"):
        with it("should compile after the story transform"):
            import ast
            import importlib.util

            loader_path = Path(__file__).parent / "templates" / "py" / "story_test.py"
            spec = importlib.util.spec_from_file_location("story_test_loader", loader_path)
            loader = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(loader)
            source = 'from __future__ import annotations' + chr(10) + 'with story("Get Sim"):' + chr(10) + '    pass' + chr(10)
            tree = loader.StoryNodeTransformer().visit(ast.parse(source))
            ast.fix_missing_locations(tree)
            expect(compile(tree, "get_sim_story.test.py", "exec").co_filename).to(equal("get_sim_story.test.py"))

    with context("whose Then calls pending, as a step not built yet does"):
        with before.all:
            self.scenario = _transformed_scenario(
                '    with given("a cart"):\n        cart = []\n'
                '    with when("a book is added"):\n        cart.append(1)\n'
                '    with then("the cart holds one book"):\n        assert cart\n'
                '    with and_("the total is shown"):\n        pending("not built")\n'
                '    with and_("the checkout is offered"):\n        assert cart\n'
            )

        with it("should run the Thens before it"):
            expect(_pending_of_examples(self.scenario)["Then the cart holds one book"]).to(equal(False))

        with it("should report the Then that calls pending as pending, not as passed"):
            expect(_pending_of_examples(self.scenario)["the total is shown"]).to(equal(True))

        with it("should report each Then after it as pending, as the steps after a step not built are not reached"):
            expect(_pending_of_examples(self.scenario)["the checkout is offered"]).to(equal(True))

        with it("should leave the scenario itself running"):
            expect(_pending_of(self.scenario)).to(equal(False))

    with context("whose Given or When calls pending"):
        with it("should report the whole scenario pending, since every Then stands on its setup"):
            scenario = _transformed_scenario(
                '    with given("a cart"):\n        pending("not built")\n'
                '    with then("the cart holds one book"):\n        assert cart\n'
            )
            expect(_pending_of(scenario)).to(equal(True))

    with context("whose scenario calls pending first, before its steps"):
        with it("should report the whole scenario pending"):
            scenario = _transformed_scenario(
                '    pending("not built")\n'
                '    with then("the cart holds one book"):\n        assert cart\n'
            )
            expect(_pending_of(scenario)).to(equal(True))


def _story_test_loader():
    import importlib.util

    loader_path = Path(__file__).parent / "templates" / "py" / "story_test.py"
    spec = importlib.util.spec_from_file_location("story_test_loader", loader_path)
    loader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loader)
    return loader


def _transformed_scenario(steps: str):
    """The class the story transform makes of one scenario whose steps are written in steps, indented by four spaces."""
    import ast

    source = 'with story("Fill Cart"):\n  with scenario("Add one book"):\n' + "".join(
        "  " + line + "\n" for line in steps.splitlines()
    )
    tree = _story_test_loader().StoryNodeTransformer().visit(ast.parse(source))
    story = next(each for each in tree.body if isinstance(each, ast.ClassDef))
    return next(each for each in story.body if isinstance(each, ast.ClassDef))


def _decorated(node, attribute: str):
    import ast

    call = next(each for each in node.decorator_list if each.args[0].value == attribute)
    value = call.args[1]
    return value.value if isinstance(value, ast.Constant) else value


def _pending_of(node) -> bool:
    return _decorated(node, "_pending") != ""


def _pending_of_examples(scenario) -> dict:
    import ast

    return {_decorated(each, "_example_name").removeprefix("it "): _pending_of(each)
            for each in scenario.body if isinstance(each, ast.FunctionDef) and each.name not in ("before_all", "after_all")}


def _declaring(path: str) -> list:
    """The Stories fidelities that declare the file at path, named from the project's root, as one of their own."""
    return [name for name, fidelity in Stories().fidelities.entries.items() if fidelity.declared.includes(path)]


# A file list and the graph tree show the files a fidelity declares, so a file no fidelity declares is shown nowhere.
with description("a file Stories writes under story_tests"):
    with context("that is the story test of a story directly under an epic, in Python"):
        with it("should be a file of the scenarios and the acceptance tests fidelities"):
            expect(_declaring("story_tests/fulfil-order/pack-order/pack_order_story.test.py")).to(equal(["scenarios", "acceptance_tests"]))

    with context("that is the story test of a story directly under an epic, in TypeScript"):
        with it("should be a file of the scenarios and the acceptance tests fidelities"):
            expect(_declaring("story_tests/browse-books/search-books/search_books_story.test.ts")).to(equal(["scenarios", "acceptance_tests"]))

    with context("that is the shared story file of an epic that holds its stories directly"):
        with it("should be a file of the acceptance tests fidelity"):
            expect(_declaring("story_tests/fulfil-order/fulfil-order.story.shared.py")).to(equal(["acceptance_tests"]))

    with context("that is the domain tier of an epic that holds its stories directly"):
        with it("should be a file of the acceptance tests fidelity"):
            expect(_declaring("story_tests/fulfil-order/fulfil-order.story.domain.spec.py")).to(equal(["acceptance_tests"]))

    with context("that is the server tier of an epic that holds its stories directly"):
        with it("should be a file of the acceptance tests fidelity"):
            expect(_declaring("story_tests/fulfil-order/fulfil-order.story.server.spec.py")).to(equal(["acceptance_tests"]))

    with context("that is a Python examples file in an epic's examples folder"):
        with it("should be a file of the acceptance tests fidelity"):
            expect(_declaring("story_tests/fulfil-order/examples/order_examples.py")).to(equal(["acceptance_tests"]))

    with context("that is a TypeScript examples file in a sub-epic's examples folder"):
        with it("should be a file of the acceptance tests fidelity"):
            expect(_declaring("story_tests/check-out/confirm-order/examples/order.examples.ts")).to(equal(["acceptance_tests"]))

    with context("that is the Python step library the story tests import"):
        with it("should be a file of the acceptance tests fidelity"):
            expect(_declaring("story_tests/story_test.py")).to(equal(["acceptance_tests"]))

    with context("that is a Python examples file beside the code it builds, where Python can import it"):
        with it("should be a file of the acceptance tests fidelity"):
            expect(_declaring("src/bookshop/order_examples.py")).to(equal(["acceptance_tests"]))

    with context("that is the TypeScript step library the story tests import"):
        with it("should be a file of the scenarios and the acceptance tests fidelities, which both seed a new tree with it"):
            expect(_declaring("story_tests/story-test.ts")).to(equal(["scenarios", "acceptance_tests"]))

    with context("that is the JavaScript step library the story tests import"):
        with it("should be a file of the scenarios and the acceptance tests fidelities"):
            expect(_declaring("story_tests/story-test.js")).to(equal(["scenarios", "acceptance_tests"]))

    with context("that is production code beside the story tests"):
        with it("should be no Stories fidelity's file"):
            expect(_declaring("src/bookshop/order.py")).to(equal([]))


# A step's linked domain term is an edge, names, from the step to the class the link names (the person's answer of
# 2026-11-20). The schema says which edges a type has, so validate takes an edge it declares as the type's own.
with description("the Stories schema"):
    with before.each:
        schema = (Path(__file__).resolve().parent / "model" / "schema.yaml").read_text(encoding="utf-8")
        self.step = schema.split("\nstep:\n", 1)[1].split("\n\n", 1)[0].splitlines()

    with it("should give a step the classes its linked domain terms name, which a step with no link lacks"):
        expect(self.step).to(contain("  names?: [class]"))


with description("the files of its folders Stories reads"):
    with context("at the story map"):
        with before.each:
            self.reads = Stories().reads_file_at("story_map")

        with it("should read a story map example"):
            expect(self.reads("examples", Path("manage-customer-orders/md/story-map.md"))).to(be_true)

        with it("should leave out a scenario example, which is a later fidelity's"):
            expect(self.reads("examples", Path("manage-customer-orders/md/scenario-inline.md"))).to(equal(False))

        with it("should leave out another markdown file"):
            expect(self.reads("examples", Path("manage-customer-orders/md/notes.md"))).to(equal(False))

    with context("at no fidelity"):
        with it("should leave out a whole-map example"):
            expect(Stories().reads_file_at(None)("examples", Path("telco-website/examples.md"))).to(equal(False))

    with context("at the scenarios"):
        with it("should read a scenario example"):
            reads = Stories().reads_file_at("scenarios")
            expect(reads("examples", Path("manage-customer-orders/md/scenario-inline.md"))).to(be_true)


with description("where Stories places a declared path under a fidelity's root"):
    with before.each:
        self.stories = Stories()

    with context("that is a story test, under a root inside story_tests"):
        with it("should land below the folders the root already names"):
            placed = self.stories.placed_under(PurePosixPath("story_tests/{epic}/{sub-epic}/x.py"), Path("story_tests/billing"))
            expect(placed).to(equal(Path("story_tests/billing/{sub-epic}/x.py")))

        with context("that names a folder deeper than the path goes"):
            with it("should land nowhere"):
                placed = self.stories.placed_under(PurePosixPath("story_tests/{epic}"), Path("story_tests/billing/invoices"))
                expect(placed).to(equal(None))

    with context("that is a story test, under a root inside .context"):
        with it("should land in the story_tests beside that .context"):
            placed = self.stories.placed_under(PurePosixPath("story_tests/{epic}/x.py"), Path("harness/.context/stories"))
            expect(placed).to(equal(Path("harness/story_tests/{epic}/x.py")))

    with context("that is a .context document, under a root inside .context"):
        with it("should land in that root itself"):
            placed = self.stories.placed_under(PurePosixPath(".context/story-map.md"), Path("harness/.context/stories"))
            expect(placed).to(equal(Path("harness/.context/stories/story-map.md")))
