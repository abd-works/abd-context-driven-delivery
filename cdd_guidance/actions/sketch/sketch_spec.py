"""BDD spec for Sketch toolset + ActionExpander integration.
"""

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
for _cat in ("tools", "cdd_guidance/practices", "cdd_guidance/actions"):
    _p = str(_REPO_ROOT / _cat)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from expects import be_below, be_true, contain, equal, expect
from mamba import after, before, context, description, it

from harness.agent_tools.agent_tools import AgentInstructions
from space.session.spec_support.throwaway_project import ThrowawayProject
from cdd_guidance.actions.sketch.sketch import Sketch
from harness.agent_tools.agent_tools import AgentToolSet, ToolsetReference
from harness.agent_tools.tool_call import ToolCall
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue


def _import_format_adapters() -> None:
    """Import the format adapters of every practice, as the first graph read in a run does."""
    for practice in PRACTICE_CATALOGUE.create_all():
        practice.formats.suffixes


with description("Sketch toolset") as self:
    with before.each:
        self.throwaway = ThrowawayProject()

    with after.each:
        self.throwaway.close()

    with context("with its tools listed"):
        with it("exposes find_template, save_sketch, list_sketches as tools"):
            tools = ToolsetReference.of(Sketch).made().tools
            expect(tools["find_template"].kind).to(equal("tool"))
            expect(tools["save_sketch"].kind).to(equal("tool"))
            expect(tools["list_sketches"].kind).to(equal("tool"))

        with it("exposes sketch as an action with find_template and save_sketch"):
            sketch = ToolsetReference.of(Sketch).made().tools["sketch"]
            expect(sketch.kind).to(equal("instructions"))
            expect("find_template" in sketch.tools).to(be_true)
            expect("save_sketch" in sketch.tools).to(be_true)
            expect("review_sketch" in sketch.tools).to(be_true)

    with context("find_template tool"):
        with it("returns the agent-dir template when agent_dir was set at construction"):
            import tempfile
            with tempfile.TemporaryDirectory() as agent_dir:
                templates_dir = Path(agent_dir) / "templates"
                templates_dir.mkdir()
                template_path = templates_dir / "test-sketch.md"
                template_path.write_text("# constructed agent template\n", encoding="utf-8")
                sketcher = Sketch(agent_dir=agent_dir)
                content = sketcher.find_template()
                expect(content).to(contain("constructed agent template"))

        with it("falls back to the default template when no agent_dir template exists"):
            sketcher = Sketch()
            content = sketcher.find_template(agent_dir="")
            expect(content).to(contain("heading-and-indent notation"))

        with it("returns the agent's own *-sketch.* when the templates directory contains one"):
            import tempfile
            with tempfile.TemporaryDirectory() as agent_dir:
                templates_dir = Path(agent_dir) / "templates"
                templates_dir.mkdir()
                template_path = templates_dir / "demo-sketch.md"
                template_path.write_text("# demo agent template\nrough shape\n", encoding="utf-8")
                sketcher = Sketch()
                content = sketcher.find_template(agent_dir=agent_dir)
                expect(content).to(contain("demo agent template"))

        with it("falls back to the default when agent_dir is set but the directory is missing"):
            sketcher = Sketch(session=ToolCall(project=self.throwaway.root).session)
            content = sketcher.find_template(agent_dir="does/not/exist")
            expect(content).to(contain("heading-and-indent notation"))

        with it("reads an agent_dir named from the project's root in the session's project"):
            templates_dir = self.throwaway.root / "agents" / "demo" / "templates"
            templates_dir.mkdir(parents=True)
            (templates_dir / "demo-sketch.md").write_text("# project agent template\n", encoding="utf-8")
            sketcher = Sketch(session=ToolCall(project=self.throwaway.root).session)
            content = sketcher.find_template(agent_dir="agents/demo")
            expect(content).to(contain("project agent template"))

        with it("reads the agent_dir the sketch was made with when the call names none"):
            import tempfile
            with tempfile.TemporaryDirectory() as agent_dir:
                (Path(agent_dir) / "templates").mkdir()
                (Path(agent_dir) / "templates" / "made-sketch.md").write_text("# made-with template\n", encoding="utf-8")
                content = Sketch(agent_dir=agent_dir).find_template()
                expect(content).to(contain("made-with template"))

    with context("save_sketch tool"):
        # Writing a file refreshes the session's graph, whose first read in a run imports every practice's format
        # adapters; they are imported once here, so no example pays for it.
        with before.all:
            _import_format_adapters()

        with before.each:
            self.session = ToolCall(project=self.throwaway.root).session
            self.sketcher = Sketch(session=self.session)

        with it("writes the session's sketch in the .context folder under the session root"):
            path = Path(self.sketcher.save_sketch("rough\n"))
            expect(path).to(equal(self.session.work_root / ".context" / f"{self.session.name}-sketch.md"))

        with it("reads the sketch from a file when paths is set"):
            source = self.throwaway.root / "draft.md"
            source.write_text("from the file\n", encoding="utf-8")
            path = self.sketcher.save_sketch(paths=str(source))
            expect(Path(path).read_text(encoding="utf-8")).to(equal("from the file\n"))

        with it("writes a module's sketch in that module's .context folder"):
            path = Path(self.sketcher.save_sketch("rough\n", module="billing"))
            expect(path.parent).to(equal(self.session.work_root / "billing" / ".context"))

        with it("writes straight into a module that is already a .context folder"):
            path = Path(self.sketcher.save_sketch("rough\n", module="billing/.context"))
            expect(path.parent).to(equal(self.session.work_root / "billing" / ".context"))

        with it("overwrites the session's sketch when saved again"):
            self.sketcher.save_sketch("first draft\n")
            path = self.sketcher.save_sketch("second draft\n")
            expect(Path(path).read_text(encoding="utf-8")).to(equal("second draft\n"))

    with context("list_sketches tool"):
        with before.each:
            self.session = ToolCall(project=self.throwaway.root).session
            self.sketcher = Sketch(session=self.session)

        with it("returns no sketches when the .context directory does not exist"):
            expect(self.sketcher.list_sketches()).to(equal("no sketches"))

        with it("returns no sketches when the .context directory exists but is empty"):
            (self.session.work_root / ".context").mkdir(parents=True)
            expect(self.sketcher.list_sketches()).to(equal("no sketches"))

        with it("lists every *-sketch.md file in the session root's .context folder"):
            self.sketcher.save_sketch("a\n")
            (self.session.work_root / ".context" / "older-sketch.md").write_text("b\n", encoding="utf-8")
            expect(len(self.sketcher.list_sketches().splitlines())).to(equal(2))

        with it("lists a module's sketches when a module is named"):
            self.sketcher.save_sketch("a\n", module="billing")
            expect(self.sketcher.list_sketches(module="billing")).to(contain("billing"))

    with context("sketch action body"):
        with before.each:
            self.sketcher = Sketch()
            self.body = AgentInstructions.for_callable(
                Sketch.sketch, self.sketcher
            )

        with it("wires find_template and save_sketch as its tool steps"):
            expect("find_template" in self.body.tools).to(be_true)
            expect("save_sketch" in self.body.tools).to(be_true)

        with it("wires review_sketch after save_sketch as a hard review gate"):
            steps = list(self.body.tools)
            expect("review_sketch" in steps).to(be_true)
            expect("save_sketch" in steps).to(be_true)
            save_i = steps.index("save_sketch")
            expect("review_sketch" in steps[save_i:]).to(be_true)

        with it("expands prose that instructs the sketcher to persist drafts via save_sketch"):
            joined = "\n".join(self.body.prompt)
            expect(joined).to(contain("save_sketch"))

        with it("instructs pause, confirm correctness, and correct mistakes before the next question"):
            joined = "\n".join(self.body.prompt)
            expect(joined).to(contain("review_sketch"))
            expect(joined).to(contain("confirm"))
            expect(joined).to(contain("mistakes"))
            expect(joined).to(
                contain("Do not ask the next theme until that review confirms the sketch")
            )
            expect(joined).to(
                contain("save_sketch the shell in the same turn it is written")
            )

        with it("instructs carrying named review mistakes into the next sketch"):
            joined = "\n".join(self.body.prompt)
            expect(joined).to(contain("Carry forward"))
            expect(joined).to(
                contain("Do not regenerate as if those mistakes never happened")
            )
            expect(joined).to(contain("Correct the sketch"))

        with it("instructs grilling to validate the sketch rather than run disconnected"):
            joined = "\n".join(self.body.prompt)
            expect(joined).to(contain("validate what the sketch claimed"))
            expect(joined).to(contain("must not run disconnected"))

        with it("instructs batching similar questions so the loop does not run forever"):
            joined = "\n".join(self.body.prompt)
            expect(joined).to(contain("Batch similar questions"))
            expect(joined).to(contain("does not run forever"))

        with it("instructs keeping the questions when the person asks to hurry or to proceed"):
            joined = "\n".join(self.body.prompt)
            expect(joined).to(contain("hurry-keeps-the-questions"))
            expect(joined).to(contain("ask fewer, sharper questions"))

        with it("includes the grill_with_context body in sketch"):
            joined = "\n".join(self.body.prompt)
            expect(joined).to(contain("(Recommended)"))
            expect(joined).to(contain("save_sketch"))
            expect(joined).to(contain("Conduct a relentless grilling interview"))

    # Expanded from the call's arguments alone, as the MCP host expands it: nothing is run on the sketch first.
    with context("sketch action expanded for a call naming a fidelity"):
        with before.each:
            from cdd_guidance.practices.bdd.bdd import Bdd

            arguments = {"guidance": [Bdd(fidelity="behavior")]}
            sketcher = Sketch().for_call(ToolCall(arguments))
            self.prose = AgentInstructions.for_callable(Sketch.sketch, sketcher).expand(arguments).instructions

        with it("gives the practice's shared rules"):
            expect(self.prose).to(contain("observable-behavior"))

        with it("gives the fidelity's own rules"):
            expect(self.prose).to(contain("no-implementation"))

        with it("says the rules are an AI check on the sketch, not a graph query"):
            expect(self.prose).to(contain("not a graph query"))

    with context("sketch action expanded for a call naming the story map and the module map"):
        with before.each:
            from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
            from cdd_guidance.practices.stories.stories import Stories

            self.story_map = PRACTICE_CATALOGUE.create("stories").fidelities["story_map"]
            self.modules = PRACTICE_CATALOGUE.create("clean_engineering").fidelities["modules"]
            arguments = {"guidance": [Stories(fidelity="story_map"), CleanEngineering(fidelity="modules")]}
            sketcher = Sketch().for_call(ToolCall(arguments))
            self.prose = AgentInstructions.for_callable(Sketch.sketch, sketcher).expand(arguments).instructions

        with it("should ask the scoping questions before writing any shell"):
            expect(self.prose).to(contain("Ask the scoping questions first"))

        with it("should confirm the context in plain English before any shell"):
            expect(self.prose).to(contain("say back in plain English"))

        with it("should give the story map's scoping questions"):
            expect(self.prose).to(contain(self.story_map.scope))

        with it("should give the module map's scoping questions"):
            expect(self.prose).to(contain(self.modules.scope))

        with it("should give the scoping questions before the scaffold"):
            expect(self.prose.index(self.story_map.scope)).to(be_below(self.prose.index(self.story_map.scaffold)))

    with context("sketch action expanded for a call naming the UX information architecture"):
        with before.each:
            from cdd_guidance.practices.ux.ux import Ux

            arguments = {"guidance": [Ux(fidelity="ia")]}
            sketcher = Sketch().for_call(ToolCall(arguments))
            self.prose = AgentInstructions.for_callable(Sketch.sketch, sketcher).expand(arguments).instructions

        with it("should say to draw each screen in the design canvas, not as an ASCII box"):
            expect(self.prose).to(contain("Draw screens in the design canvas, never as ASCII boxes"))


with description("a fidelity a sketch works at"):
    with it("should have a Scope section wherever it has a Sketch section"):
        missing = [
            f"{practice}:{fidelity.name}"
            for practice in ("stories", "clean_engineering", "ux", "ddd", "bdd")
            for fidelity in PRACTICE_CATALOGUE.create(practice).fidelities
            if fidelity.section_text("sketch").strip() and not fidelity.scope
        ]
        expect(missing).to(equal([]))


with description("a sketch action"):
    with context("that expands with context tools"):
        with it("should include the sketch session body in sketch"):
            expect("review_sketch" in Sketch().tools).to(be_true)
            expect(Sketch.review_sketch.__doc__).to(contain("Grill must validate the sketch"))

    with context("that pauses for sketch review"):
        with it("should return the sketch-review marker from review_sketch"):
            expect(Sketch().review_sketch()).to(equal("sketch-review"))

        with it("should expose review_sketch as a tool"):
            expect("review_sketch" in Sketch().tools).to(be_true)


with description("PracticeGuidance operations for sketch"):
    with it("should not expose sketch on practice Guidance"):
        cls = type(
            ToolsetReference.parsed("cdd_guidance.patterns.cdd_architecture._examples.car_chronicle.car_chronicle:CarChronicle").made()
        )
        practice = cls()
        expect("sketch" in practice.tools).to(equal(False))
