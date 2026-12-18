"""The pattern overlays an action command names reach the instructions it answers, however the agent sends the command:
as the one string the person typed, as a list of the guidance it names with the command's words in each entry, or as
the guidance list with the session, overlays and formats as arguments of their own; and the overlays the session's
ticket chose reach every action that hands the agent its rules, with no word naming them."""

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.actions  # noqa: F401 - registers the actions with the action catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns CDD ships
from cdd_guidance.actions.generate.generate import Generate
from cdd_guidance.actions.iterate.iterate import Iterate
from cdd_guidance.actions.satisfy.satisfy import Satisfy
from harness.agent_tools.agent_tools import AgentInstructions
from harness.agent_tools.tool_call import ToolCall
from space.session import Sessions
from space.session.session import NotAPatternError
from space.session.spec_support.throwaway_project import OPEN_PROJECTS, ThrowawayProject

# The heading the architecture's shared rules come under in an action's instructions.
_ARCHITECTURE = "## Pattern overlay: cdd_architecture"
# The guidance the person's command names: one test fidelity and one code fidelity.
_FIDELITIES = ["stories-acceptance-tests", "clean-engineering-code"]


def _project_with_session():
    """A throwaway project with one session, overlaying nothing, and the session.json a command names it by."""
    project = ThrowawayProject().root
    (project / ".git").mkdir(exist_ok=True)
    session = Sessions(project).create("overlaid", project)
    return project, session, (project / ".sessions" / "overlaid" / "session.json").as_posix()


def _answered(project, action_type, recipe, arguments: dict) -> str:
    """The reply the MCP host gives an agent's call of recipe on project naming arguments."""
    return AgentInstructions.for_callable(recipe, action_type()).answer(ToolCall(arguments, project))


with description("an action command that names pattern overlays"):
    with before.all:
        # The practices' documents and the patterns' rules are read once, by a generate in a session of its own, so
        # each example pays only for its own session.
        project, _, session_file = _project_with_session()
        _answered(project, Generate, Generate.generate, {"guidance": _FIDELITIES, "session": session_file, "overlays": "cdd_architecture"})

    with after.all:
        OPEN_PROJECTS.close_all()

    with before.each:
        self.project, self.session, self.session_file = _project_with_session()

    with context("sent as the one string the person typed"):
        with it("should hold the agent to the architecture's rules"):
            guidance = f"{' '.join(_FIDELITIES)} session={self.session_file} overlays=cdd_architecture"
            expect(_answered(self.project, Generate, Generate.generate, {"guidance": guidance})).to(contain(_ARCHITECTURE))

    with context("sent as a list whose entries each carry the command's words"):
        with before.each:
            self.guidance = [f"{name} overlays=cdd_architecture session={self.session_file}" for name in _FIDELITIES]

        with it("should hold the agent to the architecture's rules"):
            expect(_answered(self.project, Generate, Generate.generate, {"guidance": self.guidance})).to(contain(_ARCHITECTURE))

        with it("should work on each guidance the entries name"):
            generate = Generate().for_call(ToolCall({"guidance": self.guidance}, self.project))
            expect([item.slug for item in generate.listed()]).to(equal(["stories", "clean-engineering"]))

    with context("sent as the guidance list with the session and the overlays as arguments of their own"):
        with it("should hold the agent to the architecture's rules"):
            arguments = {"guidance": _FIDELITIES, "session": self.session_file, "overlays": "cdd_architecture"}
            expect(_answered(self.project, Generate, Generate.generate, arguments)).to(contain(_ARCHITECTURE))

        with it("should offer the overlays and formats as arguments of the tool"):
            properties = Generate().tools["generate"].input_schema["properties"]
            expect(sorted(name for name in ("overlays", "format") if name in properties)).to(equal(["format", "overlays"]))

    with context("that names a pattern that is none of the project's"):
        with it("should refuse it, naming the patterns there are"):
            arguments = {"guidance": _FIDELITIES, "session": self.session_file, "overlays": "cdd_architectur"}
            expect(lambda: Generate().for_call(ToolCall(arguments, self.project))).to(
                raise_error(NotAPatternError, contain("cdd_architecture"))
            )

    with context("with no word naming them, on a session whose ticket chose the architecture"):
        with before.each:
            self.session.choose_overlays(["cdd_architecture"])
            self.arguments = {"guidance": _FIDELITIES, "session": self.session_file}

        with it("should hold generate's agent to the architecture's rules"):
            expect(_answered(self.project, Generate, Generate.generate, self.arguments)).to(contain(_ARCHITECTURE))

        with it("should hold satisfy's agent to the architecture's rules"):
            expect(_answered(self.project, Satisfy, Satisfy.satisfy, self.arguments)).to(contain(_ARCHITECTURE))

        with it("should hold iterate's agent to the architecture's rules"):
            expect(_answered(self.project, Iterate, Iterate.iterate, self.arguments)).to(contain(_ARCHITECTURE))
