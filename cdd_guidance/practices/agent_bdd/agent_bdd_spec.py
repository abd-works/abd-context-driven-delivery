"""BDD spec for agent_bdd run requests and in-process toolset runs."""

import shutil
import time
from contextvars import ContextVar
from pathlib import Path

from expects import be, be_true, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from cdd_guidance.practices.agent_bdd.agent import agent
from cdd_guidance.practices.agent_bdd.agent_bdd import AgentBdd
from cdd_guidance.practices.bdd.bdd import Bdd
from harness.catalog_generator.catalog_practice import CatalogPractice
from harness.graph.graph import Graph
from harness.installation.files import RulesInstallation
from harness.installation.ide_layout import IdeLayout
from harness.installation.install_target import InstallTarget
from cdd_guidance.practices.agent_bdd.agent_bdd_common import (
    AgentHarnessError,
    AgentSession,
    ToolRunDeadline,
    ToolsetInvoke,
    ToolsetRequest,
    ToolRunTimedOut,
    ToolsRunYaml,
)
from cdd_guidance.practices.agent_bdd.cursor_cli import CursorCli
from space.session.sessions import Sessions
from space.session.spec_support.throwaway_project import ThrowawayProject
import cdd_guidance.actions.sketch.sketch  # noqa: F401 - imported once here, not by the first run request that names it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_REPO_ROOT = Path(__file__).resolve().parents[3]
_CALLING_PROJECT: ContextVar[str] = ContextVar("calling_project", default="")


def _slow_run() -> str:
    time.sleep(2)
    return "finished"


def _failing_run() -> str:
    raise KeyError("unknown tool")


class _ChatWithoutAnAgent(CursorCli):
    """A cursor-agent command line whose new chat is a fixed id, so no agent is started."""

    def create_chat(self, workspace: str) -> str:
        return "3f2a1b4c-0000-4000-8000-000000000001"


with description("the Agent BDD practice"):
    with before.each:
        self.made_in_example = SPEC_FOLDERS.since()

    with it("should be a BDD practice"):
        expect(issubclass(AgentBdd, Bdd)).to(be_true)

    with it("should work at BDD's fidelities"):
        expect(list(AgentBdd(fidelity=None).fidelities.entries)).to(equal(list(Bdd(fidelity=None).fidelities.entries)))

    with it("should carry its own document's shared rules"):
        expect(AgentBdd(fidelity=None).section_text("shared rules")).to(contain("instruct_use_tool"))

    with context("with a knowledge graph that holds BDD as well"):
        with before.all:
            self.bdd = Bdd(fidelity=None)
            self.agent_bdd = AgentBdd(fidelity=None)
            self.graph = Graph(practices=[self.agent_bdd, self.bdd])

        with it("should share BDD's reading, so the graph reads BDD once"):
            expect(self.agent_bdd.reading).to(be(self.bdd.reading))

        with it("should share BDD's formats"):
            expect(self.agent_bdd.formats).to(be(self.bdd.formats))

        with it("should answer the BDD practice itself when asked for BDD"):
            expect(self.graph.practices.of(Bdd)).to(be(self.bdd))

        with it("should answer Agent BDD when asked for Agent BDD"):
            expect(self.graph.practices.of(AgentBdd)).to(be(self.agent_bdd))

    with context("with the catalogue listing it beside BDD"):
        with before.all:
            self.listed = {type(card.practice): card for card in CatalogPractice.of_practices([Bdd(fidelity=None), AgentBdd(fidelity=None)])}

        with it("should list it under its own name"):
            expect(self.listed[AgentBdd].display_name).to(equal("Agent BDD"))

        with it("should list it under its own slug"):
            expect(self.listed[AgentBdd].label).to(equal("agent-bdd"))

    with context("with a fidelity's skill and tool described"):
        with it("should describe each fidelity in its own words, which name the agent it drives, not in BDD's"):
            for fidelity in Bdd(fidelity=None).fidelities.entries:
                own = AgentBdd(fidelity=fidelity).fidelities.current.tools["instructions"].listed_description
                bdds = Bdd(fidelity=fidelity).fidelities.current.tools["instructions"].listed_description
                expect((fidelity, own == bdds, "agent" in own.lower())).to(equal((fidelity, False, True)))

        with it("should still give each fidelity BDD's guidance and rules in its instructions"):
            for fidelity in Bdd(fidelity=None).fidelities.entries:
                bdd = Bdd(fidelity=fidelity).fidelities.current
                instructions = AgentBdd(fidelity=fidelity).fidelities.current.instructions
                for part in (bdd.guidance, bdd.rules.markdown):
                    expect(instructions).to(contain((part or "").strip()))

    with context("with its rules installed beside BDD's"):
        with before.all:
            self.ide = Path(SPEC_FOLDERS.made(prefix="agent-bdd-rules-"))
            installation = RulesInstallation.into(InstallTarget(IdeLayout("Claude"), str(self.ide)))
            for practice in (Bdd, AgentBdd):
                installation.install(practice(fidelity=None).tools["rules"])
                for fidelity in Bdd(fidelity=None).fidelities.entries:
                    installation.install(practice(fidelity=fidelity).fidelities.current.tools["rules"])
            # Each rules file by its path under rules/: an install with no repository names a practice by its own folder.
            self.written = sorted(path.relative_to(self.ide / "rules").as_posix() for path in (self.ide / "rules").rglob("*.md"))

        with after.all:
            shutil.rmtree(self.ide, ignore_errors=True)

        with it("should write no fidelity rules file of its own, since it reads each fidelity's rules from BDD's document, which BDD installs"):
            expect([path for path in self.written if path.startswith("agent-bdd/")]).to(equal([]))

        with it("should still write its own shared rules, which apply to agent specs"):
            expect(self.written).to(contain("agent-bdd.md"))

        with it("should still write BDD's rules for each of its fidelities"):
            expect([path for path in self.written if path.startswith("bdd/")]).to(
                equal(sorted(f"bdd/bdd-{fidelity}.md" for fidelity in Bdd(fidelity=None).fidelities.entries))
            )

    with after.each:
        made = getattr(self, "made_in_example", None)
        if made is not None:
            made.remove()


with description("an agent spec file"):
    with context("with agent context manager"):
        with it("should enter and exit via __enter__ for in-chat harness"):
            session_file = _REPO_ROOT / "cdd_guidance" / "practices" / "agent_bdd" / ".agent_bdd_sessions" / "context-manager-spec.json"
            cm = agent(_REPO_ROOT, session_file, in_chat=True)
            block = cm.__enter__()
            try:
                expect(hasattr(block, "instruct")).to(be_true)
                expect(hasattr(block, "instruct_use_tool")).to(be_true)
            finally:
                cm.__exit__(None, None, None)

        with it("should strip prose after embedded run-request YAML in instruct_use_tool prompts"):
            prompt = (
                "Invoke this request:\n"
                "toolset: cdd_guidance.patterns.cdd_architecture._examples.car_chronicle.car_chronicle:CarChronicle\n"
                "action: repair\n"
                "Return the complete response.\n"
            )
            body = ToolsRunYaml().yaml_from_prompt(prompt)
            expect(body).to(equal("toolset: cdd_guidance.patterns.cdd_architecture._examples.car_chronicle.car_chronicle:CarChronicle\naction: repair"))

        with it("should not mistake python source for run output"):
            garbage = "lines = [f\"toolset: {invoke['toolset']}\", f\"action: {invoke['action']}\"]"
            expect(ToolsRunYaml().looks_like_tools_run_output(garbage)).to(equal(False))


with description("an in-process toolset run with a timeout"):
    with context("that finishes in time"):
        with it("should return what the run returned"):
            expect(ToolRunDeadline(5).run(lambda: "finished", "car")).to(equal("finished"))

        with it("should see the calling spec's context"):
            _CALLING_PROJECT.set("shop")
            expect(ToolRunDeadline(5).run(_CALLING_PROJECT.get, "car")).to(equal("shop"))

    with context("that fails"):
        with it("should raise the run's own error"):
            expect(lambda: ToolRunDeadline(5).run(_failing_run, "car")).to(raise_error(KeyError))

    with context("that outlives its timeout"):
        with it("should fail naming the timeout"):
            expect(lambda: ToolRunDeadline(0.01).run(_slow_run, "car")).to(raise_error(ToolRunTimedOut))


with description("a toolset run request") as self:
    with before.each:
        self.project = ThrowawayProject()
        Sessions(self.project.root).switch("checkout-flow", create=True)
        Sessions(self.project.root).switch("main")

    with after.each:
        self.project.close()

    with context("that names a session the project has"):
        with it("should make the toolset for that session, not the one the project has open"):
            invoke = ToolsetInvoke.create(
                ToolsetRequest("cdd_guidance.actions.sketch.sketch:Sketch", action="sketch", session="checkout-flow"),
                self.project.root,
            )
            expect(invoke.toolset.session.name).to(equal("checkout-flow"))

    with context("that names neither a tool nor an action"):
        with it("should be refused"):
            expect(lambda: ToolsetRequest("pkg:Tool")).to(raise_error(AgentHarnessError))

    with context("that names both a tool and an action"):
        with it("should be refused"):
            expect(lambda: ToolsetRequest("pkg:Tool", tool="scan", action="generate")).to(raise_error(AgentHarnessError))

    with context("that names an action the toolset does not have"):
        with it("should be refused when the run is made, naming the action"):
            request = ToolsetRequest("cdd_guidance.actions.sketch.sketch:Sketch", action="draw", session="checkout-flow")
            expect(lambda: ToolsetInvoke.create(request, self.project.root)).to(raise_error(AgentHarnessError, "unknown action 'draw'"))

    with context("that names a session the project does not have"):
        with it("should fail naming that session"):
            request = ToolsetRequest("cdd_guidance.actions.sketch.sketch:Sketch", action="sketch", session="billing")
            expect(lambda: ToolsetInvoke.create(request, self.project.root)).to(raise_error(AgentHarnessError, "request names session 'billing', which the project does not have"))

    with context("that names no project, while CDD_PROJECT names another"):
        with before.each:
            self.elsewhere = ThrowawayProject()

        with after.each:
            self.elsewhere.close()

        with it("should run in the project the spec gives it"):
            invoke = ToolsetInvoke.create(
                ToolsetRequest("cdd_guidance.actions.sketch.sketch:Sketch", action="sketch", session="checkout-flow"),
                self.project.root,
            )
            expect(invoke.toolset.session.name).to(equal("checkout-flow"))


with description("an agent session") as self:
    with before.each:
        self.project = ThrowawayProject()
        self.session_file = self.project.root / "agent-session.json"

    with after.each:
        self.project.close()

    with context("that has no session file yet"):
        with before.each:
            self.session = AgentSession.from_workspace(self.session_file, self.project.root, _ChatWithoutAnAgent())

        with it("should hold the chat the command line created"):
            expect(self.session.chat_id).to(equal("3f2a1b4c-0000-4000-8000-000000000001"))

        with it("should save that chat, so the next run resumes it"):
            expect(AgentSession.load(self.session_file).chat_id).to(equal("3f2a1b4c-0000-4000-8000-000000000001"))
