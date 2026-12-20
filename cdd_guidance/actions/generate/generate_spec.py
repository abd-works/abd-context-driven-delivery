"""BDD spec — Generate runs validate, including the active fidelity's rules."""
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
for _cat in ("cdd_guidance/practices", "tools", "cdd_guidance/actions"):
    _p = str(_REPO_ROOT / _cat)
    if _p not in sys.path:
        sys.path.insert(0, _p)

import shutil

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.actions.generate.generate import Generate
from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.agent_tools import AgentInstructions
from harness.agent_tools.tool_call import ToolCall
from harness.installation.context_config import ContextConfig
from harness.guidance.fixtures.sample_tool.sample_tool_host import (
    SamplePracticeGuidance,
)
from harness.mcp.mcp_server import ProjectToolsets
from space.session import Sessions
from space.session.spec_support.throwaway_project import ThrowawayProject
import cdd_guidance.patterns  # noqa: F401 - registers the patterns a session can overlay
from space.session.spec_support.spec_folders import SPEC_FOLDERS


def _made_for(project):
    """A generate made for a call on project, working in the session open there."""
    return Generate().for_call(ToolCall({}, project))


def _expanded_generate(action, arguments):
    return AgentInstructions.for_callable(Generate.generate, action).expand(
        arguments
    )


def _logged_verbs(project):
    log = project / ".sessions" / "alpha" / "session.log"
    return [line.split(" ")[1] for line in log.read_text(encoding="utf-8").splitlines() if len(line.split(" ")) > 1]


def _write_story_map(project):
    story_map = project / ".context" / "story-map.md"
    story_map.parent.mkdir(exist_ok=True)
    story_map.write_text("# (E) Sell Books\n\n## (E) Take Orders\n\n### (S) Customer --> Place Order\n", encoding="utf-8")


def _generate_line(project):
    log = project / ".sessions" / "alpha" / "session.log"
    lines = log.read_text(encoding="utf-8").splitlines()
    return next((line for line in lines if line.split(" ")[1:2] == ["generate"]), "")


with description("a generate action on practice guidance") as self:
    with before.all:
        # The first call in a process reads every practice's guidance for the session's graph, which takes most of a
        # second; made once here, outside the examples' time, so no example pays for that first read.
        warm = Path(SPEC_FOLDERS.made(prefix="generate-warm-"))
        (warm / ".git").mkdir()
        _expanded_generate(_made_for(warm), {"guidance": ["stories-story-map"]})
        shutil.rmtree(warm, ignore_errors=True)

    with before.each:
        self.made_in_example = SPEC_FOLDERS.since()
        self.throwaway = ThrowawayProject()
        self.action = Generate()

    with after.each:
        self.throwaway.close()
        made = getattr(self, "made_in_example", None)
        if made is not None:
            made.remove()

    # Satisfy names this step after asking for validate; a step that expands to nothing leaves the agent no fixes to apply.
    with context("whose fixes step is expanded"):
        with it("should tell the agent to apply the fixes the latest validate report names"):
            fixes = AgentInstructions.for_callable(Generate.generate_fixes_from_validate, self.action).expand({})
            expect(fixes.instructions).to(contain("Apply the fixes the latest validate report names"))

    with context("with a fidelity active"):
        with it("should include that fidelity's rules in the generate instructions"):
            guidance = SamplePracticeGuidance(format="markdown", fidelity="sketch")
            expanded = _expanded_generate(self.action, {"guidance": [guidance]})
            prose = expanded.instructions
            expect(prose).to(contain("sample-rule-one"))
            expect(prose).to(contain("sketch-rule"))
            expect(prose).not_to(contain("spec-rule"))
            expect(
                prose.index("sketch-rule") < prose.index("call validate with this same guidance")
            ).to(equal(True))

        with it("should list validate as a tool to call after the artifact is written"):
            guidance = SamplePracticeGuidance(format="markdown", fidelity="sketch")
            expanded = _expanded_generate(self.action, {"guidance": [guidance]})
            expect("validate" in expanded.tools).to(equal(True))
            expect(expanded.instructions).to(contain("call validate with this same guidance"))

    with context("with no named session on the project"):
        with before.each:
            self.project = Path(SPEC_FOLDERS.made(prefix="generate-"))
            (self.project / ".git").mkdir()
            self.action = _made_for(self.project)

        with after.each:
            shutil.rmtree(self.project, ignore_errors=True)

        with it("should say where each format of the artifact is saved in the main session"):
            prose = _expanded_generate(self.action, {"guidance": ["stories-story-map"]}).instructions
            expect(prose).to(contain(f"{self.project.resolve().as_posix()}/.context/story-map.md"))

    with context("with a session open"):
        with before.each:
            self.project = Path(SPEC_FOLDERS.made(prefix="generate-"))
            (self.project / ".git").mkdir()
            sessions = Sessions(self.project)
            sessions.opened.open(sessions.create("alpha", self.project), "")
            self.action = _made_for(self.project)

        with after.each:
            shutil.rmtree(self.project, ignore_errors=True)

        with it("should say where each format of the artifact is saved"):
            prose = _expanded_generate(self.action, {"guidance": ["stories-story-map"]}).instructions
            expect(prose).to(contain(f"{self.project.resolve().as_posix()}/.context/story-map.md"))

        with context("whose session overlays a pattern"):
            with before.each:
                session = Sessions(self.project).current()
                session.pattern_overlays.choose(["lern_domain_driven"])
                self.prose = _expanded_generate(_made_for(self.project), {"guidance": ["stories-story-map"]}).instructions

            with it("should record the pattern in the patterns file of the folder it writes"):
                expect((self.project / ".context" / "patterns.md").read_text(encoding="utf-8")).to(contain("- lern_domain_driven"))

            with it("should name the roles a folder can hold of the pattern"):
                expect(self.prose).to(contain("- lern_domain_driven: Boot, View, Client, Routes, Node, Domain, Store"))

        # A Claude Design canvas is made by the rules of story_canvas.md and claude_design.md: an agent handed only their
        # path in a step misses every one of them, and the greybox shell's template teaches the wrong artifact.
        with context("that generates the UX mockup in the claude_artifact format, drawn as the design canvas"):
            # One project for every example: the generate takes most of an example's time budget.
            with before.all:
                self.canvas_project = Path(SPEC_FOLDERS.made(prefix="generate-"))
                (self.canvas_project / ".git").mkdir()
                sessions = Sessions(self.canvas_project)
                sessions.opened.open(sessions.create("alpha", self.canvas_project), "")
                ux = sessions.current().practices["ux"]
                mockup = ux.of_fidelity(ux.guidance.fidelities.called("mockup"))
                mockup.choose_formats(["claude_artifact"], True)
                mockup.choose_formats(["html"], False)
                self.prose = _expanded_generate(_made_for(self.canvas_project), {"guidance": ["ux-mockup"]}).instructions

            with after.all:
                shutil.rmtree(self.canvas_project, ignore_errors=True)

            with it("should give the story canvas rules"):
                expect(self.prose).to(contain("explorer-drives-the-screen", "real-screens-not-screenshots", "walk-before-publish"))

            with it("should give the Claude Design screen rules"):
                expect(self.prose).to(contain("shown-on-edges"))

            with it("should give the canvas template, not the greybox shell's"):
                expect(self.prose).to(contain("StoryScreen("))
                expect(self.prose).not_to(contain("AI mockup template (Story Demo shell)"))

            with it("should save the canvas in the UX practice's root"):
                expect(self.prose).to(contain(f"claude_artifact: {self.canvas_project.resolve().as_posix()}/ux/design-canvas/{{version}}/project/canvas.json"))

        with context("that generates the UX mockup in the html format"):
            with it("should give the greybox shell's template"):
                prose = _expanded_generate(_made_for(self.project), {"guidance": ["ux-mockup"]}).instructions
                expect(prose).to(contain("AI mockup template (Story Demo shell)"))

        # The process says what to do first, so it opens the reply: a long reply is read from the top, and an agent that
        # meets the rules first treats the reply as a rulebook and skips the order of work.
        with context("that generates two fidelities TDD supplements"):
            # One project for every example: the generate takes most of an example's time budget.
            with before.all:
                self.supplements_project = Path(SPEC_FOLDERS.made(prefix="generate-"))
                (self.supplements_project / ".git").mkdir()
                sessions = Sessions(self.supplements_project)
                sessions.opened.open(sessions.create("alpha", self.supplements_project), "")
                listed = {"guidance": ["stories-acceptance-tests", "clean-engineering-code"]}
                self.prose = _expanded_generate(_made_for(self.supplements_project), listed).instructions

            with after.all:
                shutil.rmtree(self.supplements_project, ignore_errors=True)

            with it("should open with the TDD process, before the first rule"):
                expect(self.prose.index("### Choose the flow first") < self.prose.index("Evaluate the current context against this rule")).to(equal(True))

            with it("should give the TDD process once"):
                expect(self.prose.count("### Choose the flow first")).to(equal(1))

            with it("should still give each fidelity the TDD section written for it"):
                expect(self.prose).to(contain("One scenario at a time, in the flow's order", "Follow the flow. Crossing a boundary for the first time"))

        with context("that generates a fidelity in a format its earlier fidelity has no file in, but another format it has"):
            with before.each:
                (self.project / ".context").mkdir(exist_ok=True)
                (self.project / ".context" / "story-map.drawio").write_text("<mxfile/>\n", encoding="utf-8")
                self.prose = _expanded_generate(self.action, {"guidance": "stories-scenarios format=markdown"}).instructions

            with it("should render the earlier fidelity into that format first"):
                expect(self.prose).to(contain("render the earlier fidelity stories-story-map into markdown"))

            with it("should render it from the earlier fidelity's file in the format it has"):
                expect(self.prose).to(contain("source drawio, and paths .context/story-map.drawio"))

        # Requested 2026-11-17: a whiteboard written by Generate goes on its board in Claude, as one Render writes does.
        with context("that generates the story map to a whiteboard"):
            with before.each:
                self.expanded = _expanded_generate(self.action, {"guidance": "stories-story-map format=whiteboard"})

            with it("should say to publish each whiteboard file to its board in Claude"):
                expect(self.expanded.instructions).to(contain("is not finished until each .whiteboard file it saved is on its board in Claude"))

            with it("should list record_board, which keeps the address of a board it created"):
                expect("record_board" in self.expanded.tools).to(equal(True))

        # Seen 2026-11-21 (r3-sparky-11): acceptance tests with TypeScript chosen were handed Clean Engineering's Python
        # class template and no shape for the story test files the save line names.
        with context("that generates acceptance tests in each code language"):
            # One project for every example: each generate takes most of an example's time budget.
            with before.all:
                self.languages_project = Path(SPEC_FOLDERS.made(prefix="generate-"))
                (self.languages_project / ".git").mkdir()
                sessions = Sessions(self.languages_project)
                sessions.opened.open(sessions.create("alpha", self.languages_project), "")
                action = _made_for(self.languages_project)
                self.typescript = _expanded_generate(action, {"guidance": "stories-acceptance-tests format=typescript"}).instructions
                self.python = _expanded_generate(action, {"guidance": "stories-acceptance-tests format=python"}).instructions

            with after.all:
                shutil.rmtree(self.languages_project, ignore_errors=True)

            with context("with TypeScript chosen"):
                with it("should hand over the TypeScript shape of the shared scenarios each tier replays"):
                    expect(self.typescript).to(contain("Acceptance tests template (TypeScript)"))

                with it("should hand over Clean Engineering's reference written in TypeScript"):
                    expect(self.typescript).to(contain("Conceptual Clean Engineering Reference (TypeScript style)"))

                with it("should hand over no Python template"):
                    expect(self.typescript).not_to(contain("(Python style)"))

            with context("with Python chosen"):
                with it("should hand over the Python shape of the shared scenarios each tier replays"):
                    expect(self.python).to(contain("Acceptance tests template (Python)"))

        with context("that generates a fidelity that writes no whiteboard"):
            with it("should say nothing of publishing to a board"):
                prose = _expanded_generate(self.action, {"guidance": "stories-scenarios"}).instructions
                expect(prose).not_to(contain("on its board in Claude"))

        # Seen 2026-11-17: a session overlaying a pattern, whose practice folder names harness/**/.context, failed
        # Generate while recording the pattern in that path taken as a folder.
        with context("that overlays a pattern, its fidelity writing under a folder pattern with a wildcard"):
            with before.each:
                ContextConfig(self.project).update(practice_folders={"stories": "harness/**/.context"})
                session = Sessions(self.project).current()
                session.pattern_overlays.choose(["lern_domain_driven"])

            with it("should still answer, leaving the patterns of that folder to the agent"):
                prose = _expanded_generate(_made_for(self.project), {"guidance": ["stories-story-map"]}).instructions
                expect(prose).to(contain("story-map.md"))

        with context("that generates a fidelity in a format its earlier fidelity already has a file in"):
            with before.each:
                (self.project / ".context").mkdir(exist_ok=True)
                (self.project / ".context" / "story-map.drawio").write_text("<mxfile/>\n", encoding="utf-8")
                (self.project / ".context" / "story-map.md").write_text("# Story map\n", encoding="utf-8")
                self.prose = _expanded_generate(self.action, {"guidance": "stories-scenarios format=markdown"}).instructions

            with it("should render nothing first"):
                expect(self.prose).not_to(contain("render the earlier fidelity"))

        with context("that an MCP call names a guidance slug"):
            with before.each:
                self.action.generate(guidance="stories-story-map")

            with it("should log a generate line that names the practice and fidelity"):
                expect(_generate_line(self.project)).to(contain(" stories story_map "))

            # Generate only names the rules to follow; nothing has been checked, so the board must not count a validate.
            with it("should log no validate line"):
                expect(_logged_verbs(self.project)).not_to(contain("validate"))

            with it("should save no validation report"):
                expect((self.project / ".sessions" / "alpha" / "validation-reports").exists()).to(equal(False))

        # An agent acting on a command needs the session's folders, or it guesses where paths start and where files go.
        with context("that an agent runs it as an MCP command"):
            with before.each:
                server = ProjectToolsets(project=self.project)
                server.start((ToolsetReference.parsed("cdd_guidance.actions.generate.generate:Generate"),))
                self.reply = server.invoke("generate.generate", {"guidance": "stories-story-map"})

            with it("should name the session's session.json"):
                expect(self.reply).to(contain((self.project / ".sessions" / "alpha" / "session.json").resolve().as_posix()))

            with it("should say paths are named from the project's root"):
                expect(self.reply).to(contain(f"Name paths from the project's root, {self.project.resolve().as_posix()}, or absolute."))

            with it("should give the session.json the session works from"):
                expect(self.reply).to(contain('"name": "alpha"'))

            with it("should say where the listed practice writes"):
                expect(self.reply).to(contain(f"- stories: {self.project.resolve().as_posix()}/tests"))

            with it("should name no area, since the session has none"):
                expect(self.reply).not_to(contain("The session's areas"))

        # A session narrowed to its areas lists, checks and validates those files alone, so an agent not told of them
        # writes a file the session then leaves out.
        with context("that an agent runs in a session with a story and the code it uses in its areas"):
            with before.all:
                self.areas_project = ThrowawayProject()
                _write_story_map(self.areas_project.root)
                (self.areas_project.root / "shop").mkdir()
                (self.areas_project.root / "shop" / "cart.py").write_text("class Cart:\n    pass\n", encoding="utf-8")
                session = Sessions(self.areas_project.root).current()
                session.add_to_area("primary_area_of_change", "stories", ["sell-books/take-orders"])
                session.add_to_area("areas_depended_on", "clean_engineering", ["shop/cart"])
                server = ProjectToolsets(project=self.areas_project.root)
                server.start((ToolsetReference.parsed("cdd_guidance.actions.generate.generate:Generate"),))
                self.areas_reply = server.invoke("generate.generate", {"guidance": "stories-story-map"})

            with after.all:
                self.areas_project.close()

            with it("should name the primary area of change as where the work is written"):
                expect(self.areas_reply).to(contain("- Primary area of change, where the work is written: stories `sell-books/take-orders`"))

            with it("should name the area depended on as what the primary area uses"):
                expect(self.areas_reply).to(contain("- Areas depended on, which the primary area uses: clean_engineering `shop/cart`"))

            with it("should leave out the area that holds nothing"):
                expect(self.areas_reply).not_to(contain("- Areas impacted"))

            with it("should say to put a node written outside the areas in one"):
                expect(self.areas_reply).to(contain("put it in one with `session.add_to_area`"))

        with context("that a command names the session it is for"):
            with before.each:
                other = self.project / ".sessions" / "beta"
                other.mkdir(parents=True)
                (self.project / "src").mkdir(exist_ok=True)
                (other / "session.json").write_text('{"name": "beta", "workpath": "' + (self.project / "src").as_posix() + '"}', encoding="utf-8")
                server = ProjectToolsets(project=self.project)
                server.start((ToolsetReference.parsed("cdd_guidance.actions.generate.generate:Generate"),))
                self.reply = server.invoke("generate.generate", {"guidance": "stories-story-map session=.sessions/beta/session.json"})

            with it("should describe that session, not the one open"):
                expect(self.reply).to(contain((self.project / ".sessions" / "beta" / "session.json").resolve().as_posix()))

            with it("should name that session's root"):
                expect(self.reply).to(contain(f"The session's root is {(self.project / 'src').resolve().as_posix()}"))

            # The output paths must come from the named session too, or the agent writes the artifact under the open session's root.
            with it("should save each format under that session's root"):
                expect(self.reply).to(contain(f"{(self.project / 'src').resolve().as_posix()}/.context/story-map.md"))

        with context("that the same cdd server has already generated once"):
            with before.each:
                server = ProjectToolsets(project=self.project)
                server.start((ToolsetReference.parsed("cdd_guidance.actions.generate.generate:Generate"),))
                server.invoke("generate.generate", {"guidance": "stories-story-map"})
                server.invoke("generate.generate", {"guidance": "stories-scenarios"})

            with it("should log a generate line for each call"):
                expect(_logged_verbs(self.project).count("generate")).to(equal(2))

        with context("that an MCP call names a guidance slug and its format in one string"):
            with before.each:
                self.action.generate(guidance="ux-ia format=drawio")

            with it("should log a generate line that names the practice, fidelity, and format"):
                expect(_generate_line(self.project)).to(contain(" ux ia drawio "))

        # The person's decision (2026-11-22): nobody fills the record of a module's test tiers by hand; the generate
        # that writes the module's tests fills it, and asks for what it cannot tell.
        with context("that generates BDD development for a module the session writes its specs under"):
            # One project for both examples: the generate takes most of an example's time budget.
            with before.all:
                self.tiers_project = Path(SPEC_FOLDERS.made(prefix="generate-"))
                (self.tiers_project / ".git").mkdir()
                sessions = Sessions(self.tiers_project)
                sessions.opened.open(sessions.create("alpha", self.tiers_project), "")
                (self.tiers_project / "shop" / ".context").mkdir(parents=True)
                (self.tiers_project / "shop" / ".context" / "module-context.md").write_text("# shop\n", encoding="utf-8")
                ContextConfig(self.tiers_project).update(practice_folders={"bdd": "shop"})
                self.session = Sessions(self.tiers_project).current()
                self.prose = _expanded_generate(_made_for(self.tiers_project), {"guidance": ["bdd-development"]}).instructions

            with after.all:
                shutil.rmtree(self.tiers_project, ignore_errors=True)

            with it("should record the unit tier for that module in session.json"):
                expect(self.session.test_tiers.recorded).to(equal({"shop": {"unit": "mamba"}}))

            with it("should ask the agent to decide the server and web tiers and record them"):
                expect(self.prose).to(contain("cannot tell whether shop", "session.record_test_tier"))

        with context("that generates a fidelity that keeps no test tiers"):
            with it("should say nothing of test tiers"):
                prose = _expanded_generate(self.action, {"guidance": ["stories-story-map"]}).instructions
                expect(prose).not_to(contain("session.record_test_tier"))

    with context("with Bdd listed"):
        with it("should run generate using the practice default generate_output"):
            self.action.generate(["bdd"])
