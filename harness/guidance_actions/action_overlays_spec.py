"""The pattern overlays an action command names reach the instructions it answers, however the agent sends the command:
as the one string the person typed, as a list of the guidance it names with the command's words in each entry, or as
the guidance list with the session, overlays and formats as arguments of their own; and the overlays the session's
ticket chose reach every action that hands the agent its rules, with no word naming them. An overlays value with no
name in it names none, so it never clears the ticket's choice, and a typed word and an argument that name different
overlays are refused, naming both, so neither is dropped without a sign."""

from pathlib import Path

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.actions  # noqa: F401 - registers the actions with the action catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns CDD ships
from cdd_guidance.actions.diagnose.diagnose import Diagnose
from cdd_guidance.actions.generate.generate import Generate
from cdd_guidance.actions.grill_context.grill_context import GrillContext
from cdd_guidance.actions.iterate.iterate import Iterate
from cdd_guidance.actions.render.render import Render
from cdd_guidance.actions.satisfy.satisfy import Satisfy
from cdd_guidance.actions.sketch.sketch import Sketch
from cdd_guidance.actions.validate.validate import Validate
from harness.agent_tools.tool_call import ToolCall
from harness.guidance_actions.guidance_actions import GuidanceCommand
from harness.guidance_actions.spec_support.action_calls import ARCHITECTURE, FIDELITIES, answered, overlays_of, project_with_session
from harness.graph.pattern_overlays import NotAPatternError
from space.session.spec_support.throwaway_project import OPEN_PROJECTS


with description("an action command that names pattern overlays"):
    with before.all:
        # The practices' documents and the patterns' rules are read once, by a generate in a session of its own, so
        # each example pays only for its own session.
        # The examples that only read the answer of a generate naming the architecture share its project, whose graph
        # is then read once.
        self.generated, _, self.generated_file = project_with_session()
        answered(self.generated, Generate, Generate.generate, {"guidance": FIDELITIES, "session": self.generated_file, "overlays": "cdd_architecture"})

    with after.all:
        OPEN_PROJECTS.close_all()

    with before.each:
        self.project, self.session, self.session_file = project_with_session()

    with context("sent as the one string the person typed"):
        with it("should hold the agent to the architecture's rules"):
            guidance = f"{' '.join(FIDELITIES)} session={self.generated_file} overlays=cdd_architecture"
            expect(answered(self.generated, Generate, Generate.generate, {"guidance": guidance})).to(contain(ARCHITECTURE))

    with context("sent as a list whose entries each carry the command's words"):
        with before.each:
            self.guidance = [f"{name} overlays=cdd_architecture session={self.generated_file}" for name in FIDELITIES]

        with it("should hold the agent to the architecture's rules"):
            expect(answered(self.generated, Generate, Generate.generate, {"guidance": self.guidance})).to(contain(ARCHITECTURE))

        with it("should work on each guidance the entries name"):
            generate = Generate().for_call(ToolCall({"guidance": self.guidance}, self.generated))
            expect([item.slug for item in generate.listed()]).to(equal(["stories", "clean-engineering"]))

    with context("sent as the guidance list with the session and the overlays as arguments of their own"):
        with it("should hold the agent to the architecture's rules"):
            arguments = {"guidance": FIDELITIES, "session": self.generated_file, "overlays": "cdd_architecture"}
            expect(answered(self.generated, Generate, Generate.generate, arguments)).to(contain(ARCHITECTURE))

        with it("should offer the overlays and formats as arguments of the tool"):
            properties = Generate().tools["generate"].input_schema["properties"]
            expect(sorted(name for name in ("overlays", "format") if name in properties)).to(equal(["format", "overlays"]))

        with it("should take the format as the formats the command writes in"):
            command = GuidanceCommand.from_call({"guidance": FIDELITIES, "format": "drawio"}, list(Generate.call_parameters))
            expect(command.formats).to(equal(("drawio",)))

    with context("sent to render, whose format is the format it renders into"):
        with it("should leave the format out of the formats the command writes in"):
            command = GuidanceCommand.from_call({"guidance": FIDELITIES, "format": "drawio"}, list(Render.call_parameters))
            expect(command.formats).to(equal(()))

    with context("that names a pattern that is none of the project's"):
        # The refusal is PatternOverlays.choose's own; what these prove is that an overlays argument reaches it at
        # all: before the argument was read, the misspelled name was dropped and the call ran with no overlay.
        with before.each:
            self.arguments = {"guidance": FIDELITIES, "session": self.session_file, "overlays": "cdd_architectur"}

        with it("should refuse it, naming the patterns there are"):
            expect(lambda: Generate().for_call(ToolCall(self.arguments, self.project))).to(
                raise_error(NotAPatternError, contain("the patterns are", "cdd_architecture"))
            )

        with it("should leave the session's overlays as they were"):
            try:
                Generate().for_call(ToolCall(self.arguments, self.project))
            except NotAPatternError:
                pass
            expect(overlays_of(self.project)).to(equal([]))

    with context("sent to validate, which only reads, on code generated with another pattern"):
        # One validate for the context: the session.json it leaves and the report it answers are what each example reads.
        with before.all:
            self.checked, _, checked_file = project_with_session()
            self.session_json = Path(checked_file)
            shop = self.checked / "shop"
            (shop / ".context").mkdir(parents=True)
            (shop / "cart.py").write_text("class Cart:\n    def add(self, book):\n        return book\n", encoding="utf-8")
            (shop / ".context" / "patterns.md").write_text("# Patterns\n\n- lern_domain_driven\n", encoding="utf-8")
            self.before = self.session_json.read_bytes()
            arguments = {"guidance": "clean-engineering-code", "session": checked_file, "overlays": "cdd_architecture", "paths": ["shop"]}
            self.report = answered(self.checked, Validate, Validate.validate, arguments)

        with it("should leave the session's session.json as it was, so nothing is committed or pushed"):
            expect(self.session_json.read_bytes()).to(equal(self.before))

        with it("should hold the report to the pattern the call names"):
            expect(self.report).to(contain(ARCHITECTURE))

        with it("should not hold the report to the pattern the content was generated with"):
            expect(self.report).not_to(contain("## Pattern overlay: lern_domain_driven"))

    with context("sent to validate twice with the same overlay"):
        with before.all:
            self.twice, _, twice_file = project_with_session()
            self.twice_json = Path(twice_file)
            (self.twice / "shop").mkdir()
            (self.twice / "shop" / "cart.py").write_text("class Cart:\n    def add(self, book):\n        return book\n", encoding="utf-8")
            self.twice_before = self.twice_json.read_bytes()
            arguments = {"guidance": "clean-engineering-code", "session": twice_file, "overlays": "cdd_architecture", "paths": ["shop"]}
            answered(self.twice, Validate, Validate.validate, arguments)
            self.second = answered(self.twice, Validate, Validate.validate, arguments)

        with it("should hold the second report to the pattern too"):
            expect(self.second).to(contain(ARCHITECTURE))

        with it("should still leave the session's session.json as it was"):
            expect(self.twice_json.read_bytes()).to(equal(self.twice_before))

    with context("sent to validate naming a pattern that is none of the project's"):
        with before.each:
            self.arguments = {"guidance": "clean-engineering-code", "session": self.session_file, "overlays": "cdd_architectur", "paths": []}

        with it("should refuse it, naming the patterns there are"):
            expect(lambda: answered(self.project, Validate, Validate.validate, self.arguments)).to(
                raise_error(NotAPatternError, contain("the patterns are", "cdd_architecture"))
            )

        with it("should leave the session's overlays as they were"):
            try:
                answered(self.project, Validate, Validate.validate, self.arguments)
            except NotAPatternError:
                pass
            expect(overlays_of(self.project)).to(equal([]))

    with context("typed in the guidance and sent as an argument, naming different overlays"):
        with it("should refuse the call, naming both"):
            from harness.guidance_actions.guidance_actions import OverlaysDisagree

            arguments = {"guidance": f"{' '.join(FIDELITIES)} overlays=lern_domain_driven", "overlays": "cdd_architecture"}
            expect(lambda: GuidanceCommand.from_call(arguments, list(Generate.call_parameters))).to(
                raise_error(OverlaysDisagree, contain("lern_domain_driven", "cdd_architecture"))
            )

    with context("typed in the guidance and sent as an argument, naming the same overlays"):
        with it("should hold them"):
            arguments = {"guidance": f"{' '.join(FIDELITIES)} overlays=cdd_architecture", "overlays": " cdd_architecture "}
            expect(GuidanceCommand.from_call(arguments, list(Generate.call_parameters)).overlays).to(equal(("cdd_architecture",)))

    with context("with no word naming them, on a session whose ticket chose the architecture"):
        # One project for the context, whose checkout's graph is read once for every action's answer; each example
        # lays the architecture on again, so one whose call cleared it cannot pass the next.
        with before.all:
            self.chosen, self.chosen_session, chosen_file = project_with_session()
            self.arguments = {"guidance": FIDELITIES, "session": chosen_file}

        with before.each:
            self.chosen_session.pattern_overlays["cdd_architecture"].apply()

        with it("should hold generate's agent to the architecture's rules"):
            expect(answered(self.chosen, Generate, Generate.generate, self.arguments)).to(contain(ARCHITECTURE))

        with it("should hold satisfy's agent to the architecture's rules"):
            expect(answered(self.chosen, Satisfy, Satisfy.satisfy, self.arguments)).to(contain(ARCHITECTURE))

        with it("should hold iterate's agent to the architecture's rules"):
            expect(answered(self.chosen, Iterate, Iterate.iterate, self.arguments)).to(contain(ARCHITECTURE))

        with it("should hold sketch's agent to the architecture's rules"):
            expect(answered(self.chosen, Sketch, Sketch.sketch, self.arguments)).to(contain(ARCHITECTURE))

        with it("should hold grill's agent to the architecture's rules"):
            expect(answered(self.chosen, GrillContext, GrillContext.grill, self.arguments)).to(contain(ARCHITECTURE))

        with it("should hold diagnose's agent to the architecture's rules"):
            expect(str(Diagnose().tools["diagnose"].answer(ToolCall(self.arguments, self.chosen)))).to(contain(ARCHITECTURE))

        with context("and an overlays value with no name in it"):
            with it("should keep the ticket's overlays when the argument is empty"):
                arguments = {**self.arguments, "overlays": ""}
                expect(answered(self.chosen, Generate, Generate.generate, arguments)).to(contain(ARCHITECTURE))

            with it("should keep the ticket's overlays when the argument is only spaces and commas"):
                arguments = {**self.arguments, "overlays": "  , "}
                expect(answered(self.chosen, Generate, Generate.generate, arguments)).to(contain(ARCHITECTURE))

            with it("should keep the ticket's overlays when the typed word is empty"):
                guidance = f"{' '.join(FIDELITIES)} session={self.arguments['session']} overlays="
                expect(answered(self.chosen, Generate, Generate.generate, {"guidance": guidance})).to(contain(ARCHITECTURE))

            with it("should keep the ticket's overlays when each listed entry's word is empty"):
                guidance = [f"{name} overlays= session={self.arguments['session']}" for name in FIDELITIES]
                expect(answered(self.chosen, Generate, Generate.generate, {"guidance": guidance})).to(contain(ARCHITECTURE))

    # Card 3dc24bb100e7: an overlay adds prose to one action at one fidelity of one practice, from the blocks of its
    # document's Action guidance section; the CDD tool's are the first.
    with context("on a session whose ticket chose the CDD tool"):
        with before.all:
            self.tooled, self.tooled_session, tooled_file = project_with_session()
            self.model = {"guidance": ["clean-engineering-model"], "session": tooled_file}
            self.story_map = {"guidance": ["stories-story-map"], "session": tooled_file}

        with before.each:
            self.tooled_session.pattern_overlays["cdd_tool"].apply()

        with it("should hand generate's agent at Clean Engineering's model the CDD tool's guidance for it"):
            expect(answered(self.tooled, Generate, Generate.generate, self.model)).to(contain("### Model the domain as resources"))

        with it("should hand generate's agent at the story map none of the CDD tool's action guidance"):
            expect(answered(self.tooled, Generate, Generate.generate, self.story_map)).not_to(contain("## Action guidance: cdd_tool"))

        with it("should hand validate's agent at Clean Engineering's model the CDD tool's guidance for it"):
            action = Validate().for_call(ToolCall(self.model, self.tooled))
            expect(action.brief.action_guidance()).to(contain("### Model the domain as resources"))
