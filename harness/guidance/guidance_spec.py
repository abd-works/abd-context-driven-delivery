"""BDD spec — context / practice / fidelity guidance read."""
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
for _cat in ("cdd_guidance/practices", "tools", "cdd_guidance/actions"):
    _p = str(_REPO_ROOT / _cat)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from expects import be_below, contain, equal, expect
from mamba import before, context, description, it

from harness.guidance.fixtures.sample_tool.sample_tool_host import (
    SampleGuidance,
    SamplePracticeGuidance,
    SamplePracticeWithFidelities,
)
from harness.guidance.fixtures.split_tool.split_tool import SplitPracticeGuidance
from harness.guidance.guidance import PracticeGuidance
from harness.markdown import HTML, Markdown
from harness.hooks.hook_server import HookPayload
from harness.hooks.hooks import Hook
from harness.mcp.mcp_annotations import Mcp
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.actions  # noqa: F401 - registers the actions with the action catalogue

_READS_PER_FIDELITY = 10


def _read_together(*fidelities) -> dict[str, list[str]]:
    """Each fidelity's instructions read on its own thread, every thread started at once, as MCP calls arrive."""
    import threading

    start = threading.Barrier(len(fidelities) * _READS_PER_FIDELITY)
    read: dict[str, list[str]] = {fidelity.name: [] for fidelity in fidelities}

    def read_instructions(fidelity) -> None:
        start.wait()
        read[fidelity.name].append(fidelity.instructions)

    threads = [
        threading.Thread(target=read_instructions, args=(fidelity,))
        for fidelity in fidelities
        for _ in range(_READS_PER_FIDELITY)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return read


with description("context guidance"):
    with context("with the instructions property read"):
        with it(
            "should join context, guidance, formatted rules, and the template for the active format"
        ):
            guidance = SampleGuidance(format="markdown")
            text = guidance.instructions
            expect(text).to(contain("sample preamble"))
            expect(text).to(contain("known prose for guidance in sample tool"))
            expect(text).to(contain("sample-rule-one"))
            expect(text).to(contain("## Shared rules"))
            expect(text).to(contain("active format template body for sample tool"))

        with it("should use overview as the skill and MCP copy for instructions"):
            guidance = SampleGuidance(format="markdown")
            copy = guidance.tools["instructions"].description
            expect(copy).to(equal(guidance.overview.strip()))
            expect(copy).not_to(contain("known prose for guidance in sample tool"))

        with it(
            "should expose instructions as one compound property not as a single markdown label"
        ):
            guidance = SampleGuidance(format="markdown")
            expect(guidance.instructions).not_to(equal(guidance.overview))
            expect(guidance.instructions).not_to(equal(guidance.guidance))
            expect(guidance.instructions).to(contain(guidance.overview.strip()))
            expect(guidance.instructions).to(contain(guidance.guidance.strip()))

    with context("with the rules collection and the rules markdown read"):
        with it("should keep parsed rules on rules and the section text on rules.markdown"):
            guidance = SampleGuidance(format="markdown")
            expect("sample-rule-one" in guidance.rules.entries).to(equal(True))
            expect(guidance.rules.markdown).to(contain("sample rule one"))

        with it("should inject rules markdown when the agent writes a matching path"):
            guidance = SampleGuidance(format="markdown")
            result = guidance.rules.inject_rules(
                HookPayload({
                    "tool_name": "Write",
                    "tool_input": {"path": "pkg/foo_sample_bar.py"},
                })
            )
            expect(result).to(equal({}))
            inject = type(guidance.rules).inject_rules
            from harness.hooks.hooks import Hook

            expect(Hook.annotates(inject)).to(equal(True))
            expect(Hook.disabled_on(inject)).to(equal(True))
            expect(Hook.name_given(inject)).to(equal("postToolUse"))

        with it("should list inject_rules on tools but not enroll a disabled hook"):
            guidance = SampleGuidance(format="markdown")
            expect("inject_rules" in guidance.tools).to(equal(True))
            expect(guidance.tools["inject_rules"].is_published_to(Hook)).to(equal(False))
            expect("inject_rules" in guidance.rules.tools).to(equal(True))

        with it("should rehost inject_rules on the practice so install enrolls CleanEngineering"):
            from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering

            guidance = CleanEngineering()
            expect(type(guidance.tools["inject_rules"].toolset).__name__).to(
                equal("CleanEngineering")
            )

        with it("should inject the matching fidelity rules when a practice file is written"):
            from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering

            result = CleanEngineering().rules.inject_rules(
                HookPayload({
                    "tool_name": "Write",
                    "tool_input": {
                        "path": "cdd_guidance/actions/validate/validate.py",
                    },
                })
            )
            expect(result).to(equal({}))

        with it("should not inject after Read using the parented practice rules collection"):
            from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering

            result = CleanEngineering().rules.inject_rules(
                HookPayload({
                    "tool_name": "Read",
                    "tool_input": {"path": "cdd_guidance/actions/validate/validate.py"},
                })
            )
            expect(result).to(equal({}))

        with it("should inject matching code rules for an absolute path in any folder"):
            from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering

            result = CleanEngineering().rules.inject_rules(
                HookPayload({
                    "hook_event_name": "afterFileEdit",
                    "file_path": r"C:\dev\other-repo\src\cart.py",
                })
            )
            expect(result).to(equal({}))

        with it("should not inject rules markdown when the agent writes a non-matching path"):
            guidance = SampleGuidance(format="markdown")
            result = guidance.rules.inject_rules(
                HookPayload({
                    "tool_name": "Write",
                    "tool_input": {"path": "pkg/other.py"},
                })
            )
            expect(result).to(equal({}))


with description("a context tool module with one domain markdown file named for the context tool") as self:
    with before.each:
        self.guidance = SamplePracticeGuidance(format="markdown")

    with context("with the overview property read"):
        with it("should return the Overview preamble"):
            expect(self.guidance.overview).to(contain("sample preamble"))

    with context("with the guidance property read"):
        with it("should return the Guidance section body only"):
            expect(self.guidance.guidance).to(contain("known prose for guidance in sample tool"))
            expect(self.guidance.guidance).not_to(contain("sample preamble"))

    with context("with the instructions property read"):
        with it("should join context, guidance, formatted rules, and the template for the active format"):
            text = self.guidance.instructions
            expect(text).to(contain("sample preamble"))
            expect(text).to(contain("known prose for guidance in sample tool"))
            expect(text).to(contain("active format template body for sample tool"))
            expect(text).to(contain("sketch guidance body only"))

    with context("with a templates folder beside the module"):
        with context("with template files such as slug-templates and slug-sketch inside the folder"):
            with context("with the templates property read"):
                with it("should return the active format template body"):
                    expect(self.guidance.templates).to(contain("active format template body for sample tool"))

            with context("with one format key selected"):
                with it("should return the file content at the mapped path"):
                    expect(self.guidance.instructions).to(contain("active format template body for sample tool"))


with description("a context tool module with section files and subsection folders named for the context tool") as self:
    with before.each:
        self.guidance = SplitPracticeGuidance(format="markdown")

    with context("with the overview property read"):
        with it("should return the Overview preamble"):
            expect(self.guidance.overview).to(contain("split preamble from contexts file"))

    with context("with the guidance property read"):
        with it("should return the Guidance section body only"):
            expect(self.guidance.guidance).to(contain("split guidance section body only"))

    with context("with a Shared rules section containing rule bullets"):
        with context("with the rules property read"):
            with it("should parse bullets into a rules collection"):
                expect("split-rule" in self.guidance.rules.entries).to(equal(True))


with description("a context tool module with one domain markdown file named for the context tool and fidelity sections") as self:
    with before.each:
        self.practice = SamplePracticeWithFidelities(format="markdown")
        self.sketch = self.practice.fidelities.entries["sketch"]
        self.spec = self.practice.fidelities.entries["spec"]

    with context("with a Stage attribute on the fidelity markdown"):
        with it("should set stage on that fidelity guidance"):
            expect(self.sketch.stage).to(equal("discovery"))
            expect(self.spec.stage).to(equal("specification"))

    with context("with the guidance property read on fidelity guidance"):
        with it("should return Guidance under that fidelity name only"):
            expect(self.sketch.guidance).to(contain("sketch guidance body only"))
            expect(self.sketch.guidance).not_to(contain("spec guidance body only"))

    with context("with the rules property read on fidelity guidance"):
        with it("should return a rules collection for that fidelity name only"):
            expect("sketch-rule" in self.sketch.rules.entries).to(equal(True))

        with it("should not include rules from sibling fidelity sections"):
            expect("spec-rule" in self.sketch.rules.entries).to(equal(False))

    with context("with the instructions property read on fidelity guidance"):
        with it("should include the parent overview, guidance, and shared rules"):
            text = self.sketch.instructions
            expect(text).to(contain("sample preamble"))
            expect(text).to(contain("known prose for guidance in sample tool"))
            expect(text).to(contain("sample-rule-one"))

        with it("should still include this fidelity's own guidance and rules"):
            expect(self.sketch.instructions).to(contain("sketch guidance body only"))
            expect(self.sketch.instructions).to(contain("sketch-rule"))
            expect(self.sketch.instructions).to(contain("#### Rules"))

        with it("should put the fidelity template under a Template heading"):
            from cdd_guidance.practices.stories.stories import Stories

            story_map = Stories(fidelity="story_map").fidelities.entries["story_map"]
            text = story_map.instructions
            expect(text).to(contain("#### Template"))
            expect(text.index("#### Template")).to(be_below(text.index("Story Map")))

    # The fidelities are read together once, and every example only reads what they gave.
    with context("with two fidelities of one practice reading their instructions at the same time"):
        with before.all:
            from cdd_guidance.practices.stories.stories import Stories

            self.stories = Stories(fidelity="story_map")
            fidelities = self.stories.fidelities.entries
            self.read = _read_together(fidelities["story_map"], fidelities["scenarios"])

        with it("should give the story map fidelity the story map template"):
            expect(all("artifact: [story-map]" in text for text in self.read["story_map"])).to(equal(True))

        with it("should give the scenarios fidelity the scenarios template"):
            expect(all("artifact: [story-scenarios]" in text for text in self.read["scenarios"])).to(equal(True))

        with it("should leave the practice at its current fidelity"):
            expect(self.stories.fidelities.current.name).to(equal("story_map"))

    with context("with two fidelities declared shallower before deeper in the collection"):
        with context("with the instructions property read on the deeper fidelity guidance"):
            with it("should not include prior fidelity sections in the overview"):
                expect(self.spec.overview).not_to(contain("sketch guidance body only"))
                expect(self.spec.instructions).not_to(contain("sketch guidance body only"))

            with it("should not include later fidelity sections or sibling templates"):
                expect(self.sketch.overview).not_to(contain("spec guidance body only"))

        with context("with a markdown-backed property read as HTML on the deeper fidelity guidance"):
            with it("should return HTML formatted from that fidelity section body"):
                rendered = HTML.from_markdown(self.spec.guidance)
                expect(str(rendered)).to(contain("<p>"))
                expect(str(rendered)).to(contain("spec guidance body only"))

        with context("with the rules property read on the deeper fidelity guidance"):
            with it("should match the same bullets already formatted into fidelity instructions"):
                expect(self.spec.instructions).to(contain("spec-rule"))


with description("a guidance collection of context guidance children") as self:
    with before.each:
        self.practice = SamplePracticeWithFidelities(format="markdown")
        self.collection = self.practice.fidelities

    with context("with the class annotated as a toolset collection"):
        with it("should be a ToolSetCollection without subclassing it in the source"):
            from harness.agent_tools.agent_tools import ToolSetCollection

            expect(isinstance(self.collection, ToolSetCollection)).to(equal(True))
            from harness.agent_tools.agent_tools import ToolSetCollectionAnnotation

            expect(ToolSetCollectionAnnotation.annotates(type(self.collection))).to(equal(True))
            from harness.markdown import MarkdownCollection

            expect(isinstance(self.collection, MarkdownCollection)).to(equal(True))

    with context("with the instructions property read on the collection"):
        with it("should list instructions on the collection tools"):
            expect("instructions" in self.collection.tools).to(equal(True))
            expect(self.collection.tools["instructions"].is_published_to(Mcp)).to(equal(True))

        with it("should join each child instructions string"):
            text = self.collection.instructions
            expect(text).to(contain("sketch guidance body only"))
            expect(text).to(contain("spec guidance body only"))

        with it("should return one child's instructions from that child"):
            text = self.collection["sketch"].instructions
            expect(text).to(contain("sketch guidance body only"))
            expect(text).not_to(contain("spec guidance body only"))

    with context("with the rules property read on the collection"):
        with it("should return a rules collection keyed by each child key"):
            expect("sketch" in self.collection.rules.entries).to(equal(True))

        with it("should keep each child's rules under that child's key"):
            child_rules = self.collection.rules.entries["sketch"]
            expect("sketch-rule" in child_rules.entries).to(equal(True))

        with it("should return every child rule's validate instructions in one shot"):
            expect(self.collection.rules.validate).to(contain("sketch-rule"))


with description("practice guidance with fidelities examples and templates beside the module") as self:
    with before.each:
        self.guidance = SamplePracticeWithFidelities(format="markdown")

    with context("with the instructions property read on practice guidance"):
        with it(
            "should join this practice's own instructions with the fidelities collection instructions"
        ):
            text = self.guidance.instructions
            expect(text).to(contain("sample preamble"))
            expect(text).to(contain("sketch guidance body only"))
            expect(text).to(contain("spec guidance body only"))

        with it("should not inline examples into instructions"):
            expect(self.guidance.instructions).not_to(contain("example file not inlined"))

    with context("with the examples property read on practice guidance"):
        with it("should return examples folder content as a separate property not inside instructions"):
            expect(self.guidance.examples).to(contain("example file not inlined"))

    with context("with the guidance instruction expanded"):
        with it("should show the examples under a heading that takes structure from the sources, not from them"):
            text = self.guidance.instruction("guidance").expand({}).instructions
            heading = "## Examples\n\nThese examples show notation, naming, depth, and tone."
            takes_structure = "take the structure of what you write from your sources, never from an example.\n\n"
            expect(text.index(heading) < text.index(takes_structure) < text.index("example file not inlined")).to(equal(True))

    with context("with a markdown-backed property read as HTML on practice guidance"):
        with it("should return HTML formatted from that property extract"):
            rendered = Markdown.from_label(self.guidance, "guidance").html()
            expect(str(rendered)).to(contain("<p>"))

    with context("with fidelity set at invoke on practice guidance"):
        with it("should resolve active format from the named fidelity's own format"):
            first = self.guidance.fidelities
            first.current = first["sketch"]
            self.guidance.format = first["sketch"].own_format or self.guidance.format
            expect(self.guidance.fidelities is first).to(equal(True))
            expect(self.guidance.toolset_collections).to(equal([first]))
            expect(self.guidance.fidelities.current.name).to(equal("sketch"))


with description("practice and fidelity template files"):
    with context("with a fidelity-named file under templates/{format}"):
        with it("should load that file"):
            from cdd_guidance.practices.stories.stories import Stories

            text = Stories(fidelity="story_map", format="markdown").templates
            expect(text).to(contain("Story Map"))
            expect(text).not_to(contain("Stories sketch"))

    with context("with no fidelity-named file"):
        with it("should load the practice-named template"):
            from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering

            text = CleanEngineering(fidelity="model", format="markdown").templates
            expect(text).to(contain("clean_engineering markdown template"))

        with it("should load that same practice-named template for every fidelity"):
            from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering

            code = CleanEngineering(fidelity="code", format="markdown").templates
            model = CleanEngineering(fidelity="model", format="markdown").templates
            expect(model).to(equal(code))

    with context("with no fidelity-named file and no practice-named template"):
        with it("should return no template"):
            from cdd_guidance.practices.ddd.ddd import Ddd

            expect(Ddd(fidelity="bounded_context", format="python").templates).to(equal(""))
            expect(Ddd(fidelity="model", format="python").templates).to(
                equal("")
            )

    with context("with a practice schema file"):
        with it("should return that schema and tell actions to conform to it"):
            from cdd_guidance.practices.stories.stories import Stories

            stories = Stories()
            expect(stories.schema.text).to(contain("epic:"))
            expect(stories.schema_guide()).to(contain("conforms to this schema"))
            expect(stories.instructions).to(contain(stories.schema.text))
            scenarios = stories.fidelities.entries["scenarios"]
            expect(scenarios.instructions).to(contain("conforms to this schema"))
            expect(scenarios.instructions).to(contain("story:"))


with description("a fidelity read from its practice's document"):
    with before.all:
        from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE

        self.stories = PRACTICE_CATALOGUE.create("stories")
        self.story_map = self.stories.fidelities["story_map"]

    with context("with a ```yaml settings block"):
        with it("should hold the approach's stage its block names"):
            from harness.guidance.stages import STAGES

            expect(self.story_map.approach_stage is STAGES.of("discovery")).to(equal(True))

        with it("should take the files its block says it writes"):
            expect(self.story_map.outputs["markdown"]).to(equal(".context/story-map.md"))

        # The person, 2026-12-20: "Can we go back to per fidelity defaults?"
        with it("should take the format its others are drawn from by default, as its block names it"):
            expect(self.story_map.default_master).to(equal("diagram"))

        with it("should leave a setting it does not know to its reader"):
            from harness.guidance.guidance import FidelityGuidance

            fidelity = FidelityGuidance.from_block("sample", '```yaml\nglobs: "**/*.md"\nstage: discovery\n```')
            expect(hasattr(fidelity, "globs")).to(equal(False))

        # Every view names a fidelity by its own title, so none rebuilds it from the fidelity's name.
        with it("should be titled by its name in words when its block gives no title"):
            from harness.guidance.guidance import FidelityGuidance

            fidelity = FidelityGuidance.from_block("front_end_code", "```yaml\nstage: implementation\n```")
            expect((fidelity.title, fidelity.short_title)).to(equal(("Front end code", "Front end code")))

        with it("should take the title and the short title its block gives"):
            from harness.guidance.guidance import FidelityGuidance

            fidelity = FidelityGuidance.from_block("ia", "```yaml\ntitle: Information architecture\nshort_title: Info architecture\n```")
            expect((fidelity.title, fidelity.short_title)).to(equal(("Information architecture", "Info architecture")))

    with context("with a template in the format it works in"):
        with it("should give the file its template is read from"):
            expect(self.story_map.template_file.as_posix()).to(contain("stories/templates/md/story-map.md"))

        with it("should read its template from that file, each marker for a value its practice holds written as that value"):
            written = self.story_map.template_file.read_text(encoding="utf-8").strip()
            expect(self.story_map.templates).to(equal(self.story_map.markdown_scope.filled(written)))

        with it("should hand an author no marker for a value its practice holds"):
            expect("{{child_band" in self.story_map.templates).to(equal(False))

    with context("with a path its outputs name"):
        with it("should declare a file at the end of that path"):
            expect(self.story_map.declared.includes("app/.context/story-map.md")).to(equal(True))

        with it("should not declare a file its outputs do not name"):
            expect(self.story_map.declared.includes("app/.context/ux-context.md")).to(equal(False))

        with it("should declare it in the format whose output names it"):
            expect(self.story_map.declared.includes("app/.context/story-map.md", "markdown")).to(equal(True))

        with it("should not declare it in another format"):
            expect(self.story_map.declared.includes("app/.context/story-map.md", "drawio")).to(equal(False))

    with context("with its practice's document read twice"):
        with it("should read it once"):
            expect(self.stories.document is self.stories.document).to(equal(True))

        with it("should give the fidelity its block from that document"):
            expect(self.story_map.section).to(equal(self.stories.document.block_under("Fidelities", "story_map")))


with description("the guidance classes whose tools run only through what holds them"):
    with it("should mark the practice base class as hosted only"):
        from harness.annotations.annotation import HostedOnly
        from harness.guidance.guidance import PracticeGuidance

        expect(HostedOnly.annotates(PracticeGuidance)).to(equal(True))

    with it("should leave a practice that subclasses it a toolset of its own"):
        from cdd_guidance.practices.stories.stories import Stories
        from harness.annotations.annotation import HostedOnly

        expect(HostedOnly.annotates(Stories)).to(equal(False))
