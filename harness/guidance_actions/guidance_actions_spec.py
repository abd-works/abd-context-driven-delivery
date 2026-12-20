"""BDD spec for a guidance action: made for the session its call works in, working on the guidance the call names."""

import sys
from pathlib import Path
from types import SimpleNamespace

_REPO_ROOT = Path(__file__).resolve().parents[2]
_foreign = str(
    Path.home()
    / "OneDrive - abd.works"
    / "personal"
    / "paradise-mobile"
    / "abd-context-driven-delivery"
)
_root = str(_REPO_ROOT)
sys.path[:] = [
    p
    for p in sys.path
    if not (
        p.replace("/", "\\").lower().startswith(_foreign.lower())
        and ".venv" not in p.lower()
    )
]
if _root in sys.path:
    sys.path.remove(_root)
sys.path.insert(0, _root)
for _cat in ("tools", "cdd_guidance/practices", "cdd_guidance/actions"):
    _p = str(_REPO_ROOT / _cat)
    if _p in sys.path:
        sys.path.remove(_p)
    sys.path.insert(0, _p)
sys.path.insert(0, _root)

from expects import be, contain, equal, expect, have_key, raise_error
from mamba import after, before, context, description, it
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.actions  # noqa: F401 - registers the actions with the action catalogue
from harness.guidance_actions import GuidanceAction  # noqa: F401 - loaded with the module, not by its first example
from space.session.spec_support.throwaway_project import OPEN_PROJECTS, ThrowawayProject  # noqa: F401 - likewise


def _project() -> Path:
    """A project of its own for an example, so what its actions log never lands in the session being worked on here."""
    from space.session.spec_support.throwaway_project import ThrowawayProject

    folder = ThrowawayProject().root
    (folder / ".git").mkdir()
    return folder


def _close_projects() -> None:
    """Remove every example's project, and the cdd home it kept its open sessions in."""
    OPEN_PROJECTS.close_all()


def _open_session(project: Path, name: str) -> None:
    """Open a session called name in project, working on the whole project, as a chat's switch-session does."""
    from space.session import Sessions

    sessions = Sessions(project)
    sessions.opened.open(sessions.create(name, project), "")


def _call(guidance, project: Path | None = None):
    from harness.agent_tools.tool_call import ToolCall, ToolRequest

    return ToolCall({"guidance": guidance}, project)


with description("a guidance action"):
    with before.all:
        # The first action a process runs reads every practice's guidance for the session's graph, which takes most of a
        # second; run once here, outside the examples' time, so no example pays for that first read.
        from harness.guidance_actions import GuidanceAction

        warm = _project()
        _open_session(warm, "alpha")
        GuidanceAction().for_call(_call("stories-story-map", warm)).run(lambda item: None, action="generate")
        _close_projects()

    with after.each:
        _close_projects()

    with it("should start without opening a session"):
        from harness.guidance_actions import GuidanceAction

        expect(GuidanceAction().begin(action="sketch")).to(equal(""))

    with it("should tell the agent to pass files and stop a call that stalls"):
        from harness.guidance_actions import GuidanceAction

        text = GuidanceAction().act_quickly()
        expect(text).to(contain("10 seconds"))
        expect(text).to(contain("paths"))

    with it("should run the passed operation once when guidance is a string"):
        from harness.guidance_actions import GuidanceAction

        action = GuidanceAction()
        seen: list = []
        action._work_on("just this text")
        action.run(seen.append, action="generate")
        expect(seen).to(equal(["just this text"]))

    with it("should list a practice and a fidelity from their guidance slugs"):
        from harness.guidance_actions import GuidanceAction

        action = GuidanceAction()
        action._work_on(["stories", "clean-engineering-model"])
        listed = action.listed()
        expect([type(item).__name__ for item in listed]).to(equal(["Stories", "CleanEngineering"]))
        expect(action.work.fidelity_of(listed[0]).name).to(equal("story_map"))
        expect(action.work.fidelity_of(listed[1]).name).to(equal("model"))

    with it("should list stories at the scenarios fidelity from the short fidelity slug"):
        from harness.guidance_actions import GuidanceAction

        action = GuidanceAction()
        action._work_on(["scenarios"])
        listed = action.listed()
        expect(len(listed)).to(equal(1))
        expect(type(listed[0]).__name__).to(equal("Stories"))
        expect(action.work.fidelity_of(listed[0]).name).to(equal("scenarios"))

    with it("should list each guidance slug in one string of slugs"):
        from harness.guidance_actions import GuidanceAction

        action = GuidanceAction()
        action._work_on("stories-story-map clean-engineering-modules format=markdown")
        listed = action.listed()
        expect([type(item).__name__ for item in listed]).to(equal(["Stories", "CleanEngineering"]))

    with it("should give each guidance slug the format named in the same string"):
        from harness.guidance_actions import GuidanceAction

        action = GuidanceAction()
        action._work_on("ux-ia format=drawio")
        expect([action.work.fidelity_of(item).format for item in action.listed()]).to(equal(["drawio"]))

    with it("should keep prose made of ordinary words as guidance text"):
        from harness.guidance_actions import GuidanceAction

        action = GuidanceAction()
        action._work_on("write the story map")
        expect(action.work.each(lambda text: text)).to(equal(["write the story map"]))

    with it("should keep prose that contains a colon as guidance text"):
        from harness.guidance_actions import GuidanceAction

        action = GuidanceAction()
        prose = "Three client perspectives: prospect onboarding, subscription, and active account."
        action._work_on(prose)
        expect(action.work.each(lambda text: text)).to(equal([prose]))
        expect(action.listed()).to(equal([]))

    with it("should treat a module class ref as a listed Guidance"):
        from harness.guidance_actions import GuidanceAction

        action = GuidanceAction()
        action._work_on("cdd_guidance.practices.clean_engineering.clean_engineering:CleanEngineering")
        listed = action.listed()
        expect(len(listed)).to(equal(1))
        expect(type(listed[0]).__name__).to(equal("CleanEngineering"))

    # A word no practice answers to is a typo or a name of the agent's own; the error must say which slugs there are.
    with context("with a listed word that is no practice's or fidelity's slug"):
        with it("should say no practice or fidelity has that slug"):
            from harness.guidance_actions import GuidanceAction

            action = GuidanceAction()
            expect(lambda: action._work_on(["clean_engineering"])).to(raise_error(ValueError, contain("no practice or fidelity has the slug 'clean_engineering'")))

        with it("should list the slugs there are"):
            from harness.guidance_actions import GuidanceAction

            action = GuidanceAction()
            expect(lambda: action._work_on(["cdd"])).to(raise_error(ValueError, contain("clean-engineering-model")))

    # Exploratory testing, widget-01: one word shaped like a slug that names nothing ran as text, so generate answered
    # with no rules and render answered the word back, each with no error.
    with context("with one word, sent alone, that is shaped like a slug and names no practice or fidelity"):
        with it("should refuse a made-up word by name"):
            from harness.guidance_actions import GuidanceAction, UnknownGuidance

            expect(lambda: GuidanceAction()._work_on("wibble-wobble")).to(raise_error(UnknownGuidance, contain("no practice or fidelity has the slug 'wibble-wobble'")))

        with it("should list the slugs there are"):
            from harness.guidance_actions import GuidanceAction, UnknownGuidance

            expect(lambda: GuidanceAction()._work_on("wibble-wobble")).to(raise_error(UnknownGuidance, contain("stories-story-map")))

        with it("should refuse a real slug written in capitals, as it is refused in a list"):
            from harness.guidance_actions import GuidanceAction, UnknownGuidance

            expect(lambda: GuidanceAction()._work_on("STORIES-STORY-MAP")).to(raise_error(UnknownGuidance, contain("'STORIES-STORY-MAP'")))

        with it("should refuse a real slug written with underscores, as it is refused in a list"):
            from harness.guidance_actions import GuidanceAction, UnknownGuidance

            expect(lambda: GuidanceAction()._work_on("stories_story_map")).to(raise_error(UnknownGuidance, contain("'stories_story_map'")))

        with it("should refuse the unknown word among slugs joined by commas"):
            from harness.guidance_actions import GuidanceAction, UnknownGuidance

            expect(lambda: GuidanceAction()._work_on("stories-story-map,wibble")).to(raise_error(UnknownGuidance, contain("'wibble'")))

        with it("should still refuse it when a command word follows it"):
            from harness.guidance_actions import GuidanceAction, UnknownGuidance

            expect(lambda: GuidanceAction()._work_on("wibble-wobble format=drawio")).to(raise_error(UnknownGuidance, contain("'wibble-wobble'")))

    # Exploratory testing, widget-02: a mapping whose toolset was a practice's slug was refused with "no practice or
    # fidelity has the slug 'stories'; the slugs are stories, ...", which denies the slug it then lists.
    with context("with a mapping whose toolset is a slug"):
        with it("should work on the practice the slug names, at the fidelity the mapping names"):
            from harness.guidance_actions import GuidanceAction

            action = GuidanceAction()
            action._work_on({"toolset": "stories", "fidelity": "scenarios"})
            listed = action.listed()
            expect((type(listed[0]).__name__, action.work.fidelity_of(listed[0]).name)).to(equal(("Stories", "scenarios")))

        with it("should work on the fidelity a fidelity's slug names"):
            from harness.guidance_actions import GuidanceAction

            action = GuidanceAction()
            action._work_on({"toolset": "stories-scenarios"})
            expect(action.work.fidelity_of(action.listed()[0]).name).to(equal("scenarios"))

        with it("should refuse a toolset that is no slug by name"):
            from harness.guidance_actions import GuidanceAction, UnknownGuidance

            expect(lambda: GuidanceAction()._work_on({"toolset": "wibble"})).to(raise_error(UnknownGuidance, contain("'wibble'")))

    with context("with a mapping that names no toolset"):
        with it("should refuse it, saying a mapping names its practice in toolset"):
            from harness.guidance_actions import GuidanceAction, GuidanceMappingNamesNoToolset

            expect(lambda: GuidanceAction()._work_on({"foo": "bar"})).to(raise_error(GuidanceMappingNamesNoToolset, contain("toolset")))

    with context("with a mapping sent as text that is not JSON"):
        with it("should refuse it, naming the text and where it stops being JSON"):
            from harness.guidance_actions import GuidanceAction, GuidanceMappingUnreadable

            expect(lambda: GuidanceAction()._work_on('{"toolset": "stories",}')).to(
                raise_error(GuidanceMappingUnreadable, contain('{"toolset": "stories",} is not JSON'))
            )

    # Reported 2026-11-18: with ux off, `ux-ia` alone ran as text, so render answered the slug back and validate checked
    # nothing. Reported 2026-11-25: refusing it instead blocked every render and validate the person asked for once a
    # practice was switched off on the board; switching a practice off changes only what the board and chat show.
    with context("in a session that works on stories with ux switched off"):
        with before.each:
            from types import SimpleNamespace

            from cdd_guidance.practices.stories.stories import Stories
            from cdd_guidance.practices.ux.ux import Ux
            from harness.guidance_actions import GuidanceAction

            self.ux = Ux()
            # The session's graph holds every practice, switched on or off, so its practices are every one it has.
            every = [SimpleNamespace(name="stories", guidance=Stories()), SimpleNamespace(name="ux", guidance=self.ux)]
            session = SimpleNamespace(name="sign-up", practices=SimpleNamespace(every=every), overlays=[], graph=None)
            self.action = GuidanceAction(session)

        with it("should work on the slug of a fidelity of the practice switched off, sent alone, at that fidelity"):
            self.action._work_on("ux-ia")
            expect(self.action.listed()).to(equal([self.ux]))
            expect(self.action.work.fidelity_of(self.ux).slug).to(equal("ux-ia"))

        with it("should work on it in a list beside a practice switched on"):
            self.action._work_on(["stories-story-map", "ux-ia"])
            expect([practice.key for practice in self.action.listed()]).to(equal(["stories", "ux"]))

        with it("should work on a mapping whose toolset is the slug of the practice switched off"):
            self.action._work_on({"toolset": "ux", "fidelity": "ia"})
            expect(self.action.listed()).to(equal([self.ux]))

        with it("should read a slug of the practice it works on as guidance, not text"):
            self.action._work_on("stories-story-map")
            expect(self.action.work.text).to(equal(None))

    with it("should run the passed operation on each Guidance when guidance is a list"):
        from harness.guidance_actions import GuidanceAction

        action = GuidanceAction()
        first, second = object(), object()
        seen: list = []
        action._work_on([first, second])
        action.run(seen.append, action="generate")
        expect(seen).to(equal([first, second]))

    with context("made for no session"):
        with it("should refuse to name the session it works in"):
            from harness.guidance_actions import GuidanceAction
            from harness.guidance_actions.guidance_actions import ActionWorksInNoSession

            expect(lambda: GuidanceAction().session).to(raise_error(ActionWorksInNoSession))

    with context("made for a call on a project"):
        with before.each:
            self.project = _project()
            _open_session(self.project, "alpha")

        with it("should work in the session open in that project"):
            from harness.guidance_actions import GuidanceAction

            action = GuidanceAction().for_call(_call("stories-story-map", self.project))
            expect(action.session.name).to(equal("alpha"))

        with it("should log its action in that session"):
            from harness.guidance_actions import GuidanceAction

            action = GuidanceAction().for_call(_call("stories-story-map", self.project))
            action.run(lambda item: None, action="generate")
            log = self.project / ".sessions" / "alpha" / "session.log"
            expect(log.read_text(encoding="utf-8")).to(contain("generate"))

        with it("should be a new action, holding none of an earlier call's guidance"):
            from harness.guidance_actions import GuidanceAction

            served = GuidanceAction()
            served.for_call(_call("stories-story-map", self.project)).listed()
            expect(served.for_call(_call(None, self.project)).listed()).to(equal([]))

        with it("should keep its fidelity when a later call works on another fidelity of the same practice"):
            from harness.guidance_actions import GuidanceAction

            served = GuidanceAction()
            scenarios = served.for_call(_call("stories-scenarios", self.project))
            scenarios.listed()
            served.for_call(_call("stories-story-map", self.project)).listed()
            expect(scenarios.work.fidelity_of(scenarios.listed()[0]).name).to(equal("scenarios"))

        with it("should work on the one practice the session holds, the same object a later call works on"):
            from harness.guidance_actions import GuidanceAction

            served = GuidanceAction()
            first = served.for_call(_call("stories-scenarios", self.project)).listed()[0]
            expect(served.for_call(_call("stories-story-map", self.project)).listed()[0]).to(be(first))

        with it("should work on the practice the session's graph holds"):
            from harness.guidance_actions import GuidanceAction

            action = GuidanceAction().for_call(_call("stories-scenarios", self.project))
            expect(action.listed()[0].reading.graph).to(be(action.session.graph))

        with context("with a call on another project"):
            with before.each:
                self.other = _project()
                _open_session(self.other, "beta")

            with it("should work in that project's session"):
                from harness.guidance_actions import GuidanceAction

                served = GuidanceAction()
                served.for_call(_call("stories-story-map", self.project))
                expect(served.for_call(_call("stories-story-map", self.other)).session.name).to(equal("beta"))

    # The session board names the ticket's session in every command it sends, so the agent works in that session.
    with context("with a ticket's session that a board command names"):
        with before.each:
            from space.session import Sessions

            self.project = _project()
            Sessions(self.project).create("sign-up", self.project)
            self.session_word = f"session={(self.project / '.sessions' / 'sign-up' / 'session.json').as_posix()}"

        with it("should still list the guidance slugs"):
            from harness.guidance_actions import GuidanceAction

            action = GuidanceAction().for_call(_call(f"stories-story-map format=markdown {self.session_word}", self.project))
            expect([type(item).__name__ for item in action.listed()]).to(equal(["Stories"]))

        with it("should work in that session"):
            from harness.guidance_actions import GuidanceAction

            action = GuidanceAction().for_call(_call(f"stories-story-map {self.session_word}", self.project))
            expect(action.session.name).to(equal("sign-up"))

        with it("should find that session from a path named from the project"):
            from harness.guidance_actions import GuidanceAction

            action = GuidanceAction().for_call(_call("stories-story-map session=.sessions/sign-up/session.json", self.project))
            expect(action.session.name).to(equal("sign-up"))

        with it("should work in that session when the call names its session.json beside the guidance, as the board's command can be passed"):
            from harness.agent_tools.tool_call import ToolCall
            from harness.guidance_actions import GuidanceAction

            action = GuidanceAction().for_call(ToolCall({"guidance": "stories-story-map", "session": ".sessions/sign-up/session.json"}, self.project))
            expect(action.session.name).to(equal("sign-up"))

        with it("should list the guidance as that session's own practice"):
            from harness.guidance_actions import GuidanceAction

            action = GuidanceAction().for_call(_call(f"stories-story-map {self.session_word}", self.project))
            expect(action.listed()[0]).to(be(action.session.practices["stories"].guidance))

        with it("should work at the session's own fidelity that the slug names"):
            from harness.guidance_actions import GuidanceAction

            action = GuidanceAction().for_call(_call(f"stories-story-map {self.session_word}", self.project))
            own = action.session.practices["stories"].guidance.fidelities["story_map"]
            expect(action.work.fidelity_of(action.listed()[0])).to(be(own))

        with it("should give the format it names to the fidelity it names, which keeps it"):
            from harness.guidance_actions import GuidanceAction

            action = GuidanceAction().for_call(_call(f"stories-story-map format=drawio {self.session_word}", self.project))
            expect(action.listed()[0].fidelities["story_map"].format).to(equal("drawio"))

        # A stage Run lists the formats its chips stand for; each fidelity writes the first of them it offers.
        with it("should give each fidelity the first listed format it writes"):
            from harness.guidance_actions import GuidanceAction

            action = GuidanceAction().for_call(_call(f"stories-story-map bdd-behavior format=markdown,python {self.session_word}", self.project))
            story_map, behavior = action.listed()
            expect((story_map.fidelities["story_map"].format, behavior.fidelities["behavior"].format)).to(equal(("markdown", "python")))

        # A diagram chip stands for drawio and claude_artifact; the fidelity is worked in each of them, one after the other.
        with it("should work a fidelity once in each listed format it writes, in the order listed"):
            from harness.guidance_actions import GuidanceAction

            action = GuidanceAction().for_call(_call(f"stories-story-map format=drawio,claude_artifact {self.session_word}", self.project))
            worked = action.work.each(lambda fidelity: fidelity.format)
            expect([str(format) for format in worked]).to(equal(["drawio", "claude_artifact"]))

        with it("should leave the format of the practice's other fidelities as it was"):
            from harness.guidance_actions import GuidanceAction

            action = GuidanceAction().for_call(_call(f"stories-story-map format=drawio {self.session_word}", self.project))
            expect(action.listed()[0].fidelities["scenarios"].format).not_to(equal("drawio"))

        with it("should choose the format a generate names for that session's fidelity, after its default"):
            from harness.guidance_actions import GuidanceAction
            from space.session import Sessions

            action = GuidanceAction().for_call(_call(f"stories-story-map format=drawio {self.session_word}", self.project))
            action.run(lambda item: None, action="generate")
            reloaded = Sessions(self.project).held.load(self.project / ".sessions" / "sign-up")
            expect(reloaded.practices["stories"].fields.fidelity("story_map").formats).to(equal(["markdown", "drawio"]))

        with it("should work in the kept format when the next command names none"):
            from harness.guidance_actions import GuidanceAction

            served = GuidanceAction()
            served.for_call(_call(f"stories-story-map format=drawio {self.session_word}", self.project)).run(
                lambda item: None, action="generate"
            )
            action = served.for_call(_call(f"stories-story-map {self.session_word}", self.project))
            expect([action.work.fidelity_of(item).format for item in action.listed()]).to(equal(["drawio"]))

        # The story editor's format chips save the formats chosen for a fidelity as a list.
        with it("should work in the first of the formats a session keeps as a list"):
            from harness.guidance_actions import GuidanceAction
            from space.session import Sessions

            session = Sessions(self.project).held.load(self.project / ".sessions" / "sign-up")
            session.record.update(lambda fields: setattr(fields.practice("stories").fidelity("story_map"), "formats", ["drawio", "markdown"]), "formats")
            action = GuidanceAction().for_call(_call(f"stories-story-map {self.session_word}", self.project))
            expect([action.work.fidelity_of(item).format for item in action.listed()]).to(equal(["drawio"]))

        with it("should keep the practice turned on when it keeps a format"):
            from harness.guidance_actions import GuidanceAction
            from space.session import Sessions

            action = GuidanceAction().for_call(_call(f"stories-story-map format=drawio {self.session_word}", self.project))
            action.run(lambda item: None, action="generate")
            reloaded = Sessions(self.project).held.load(self.project / ".sessions" / "sign-up")
            expect(reloaded.practices["stories"].enabled).to(equal(True))

        with it("should log a call in that session"):
            from cdd_guidance.actions.generate.generate import Generate

            generate = Generate()
            tool = generate._discover_instruction_members()["generate"]
            tool.invoke({"guidance": f"stories-story-map {self.session_word}"}, project=self.project)
            log = self.project / ".sessions" / "sign-up" / "session.log"
            expect(log.read_text(encoding="utf-8")).to(contain(f"tool {generate.slug}.generate"))

        with it("should work on the same Guidance when its operation names the same guidance again"):
            from harness.guidance_actions import GuidanceAction

            guidance = f"stories-story-map {self.session_word}"
            action = GuidanceAction().for_call(_call(guidance, self.project))
            first = action.listed()[0]
            action._work_on(guidance)
            expect(action.listed()[0]).to(be(first))

        with it("should keep generate's own Guidance as that session's practice once generate reads its rules"):
            from cdd_guidance.actions.generate.generate import Generate

            generate = Generate().for_call(_call(f"stories-story-map {self.session_word}", self.project))
            listed = generate.listed()[0]
            generate.rules_to_follow
            expect(generate.session.practices["stories"].guidance).to(be(listed))

        with it("should make an action started inside another work in that action's session"):
            from cdd_guidance.actions.generate.generate import Generate

            generate = Generate().for_call(_call(f"stories-story-map {self.session_word}", self.project))
            expect(generate._validate().session).to(be(generate.session))

        with it("should record a failure in that session"):
            from harness.guidance_actions import GuidanceAction

            def fail(item):
                raise RuntimeError("probe failure")

            action = GuidanceAction().for_call(_call(f"stories-story-map {self.session_word}", self.project))
            try:
                action.run(fail, action="generate")
            except RuntimeError:
                pass
            errors = self.project / ".sessions" / "sign-up" / "session.err"
            expect(errors.read_text(encoding="utf-8")).to(contain("probe failure"))

    with context("that a postToolUse hook reports has returned"):
        with it("should inject listed Guidance rules markdown"):
            from cdd_guidance.actions.generate.generate import Generate
            from harness.guidance.fixtures.sample_tool.sample_tool_host import SampleGuidance
            from harness.hooks.hook_server import HookPayload

            result = Generate().inject_rules(
                HookPayload({"tool_name": "generate.generate", "tool_input": {"guidance": [SampleGuidance(format="markdown")]}})
            )
            expect(result).to(equal({}))

        with it("should inject listed BDD rules after sketch returns without a matching path"):
            from cdd_guidance.actions.sketch.sketch import Sketch
            from harness.hooks.hook_server import HookPayload

            result = Sketch().inject_rules(
                HookPayload({"tool_name": "sketch.sketch", "tool_input": {"guidance": ["cdd_guidance.practices.bdd.bdd:Bdd"]}})
            )
            expect(result).to(equal({}))

        with it("should skip inject_rules for document"):
            from cdd_guidance.actions.document.document import Document
            from harness.guidance.fixtures.sample_tool.sample_tool_host import SampleGuidance
            from harness.hooks.hook_server import HookPayload

            result = Document().inject_rules(
                HookPayload({"tool_name": "document.document", "tool_input": {"guidance": [SampleGuidance(format="markdown")]}})
            )
            expect(result).to(equal({}))

    # Making every action CDD ships makes every practice for each of them, so they are made and asked once.
    with context("with every action CDD ships"):
        with before.all:
            import inspect

            from harness.guidance.action_catalogue import ACTION_CATALOGUE

            self.shipped = []
            for toolset_class in ACTION_CATALOGUE.toolsets:
                toolset = toolset_class()
                guidance_tools = [
                    tool
                    for tool in toolset.tools.values()
                    if "guidance" in inspect.signature(tool.callable).parameters
                ]
                toolset._work_on(["clean-engineering-model", "bdd-behavior"])
                listed = toolset.listed()
                self.shipped.append(
                    (
                        toolset_class.__name__,
                        [(tool.name, tool.docstring) for tool in guidance_tools],
                        [type(item).__name__ for item in listed],
                        [toolset.work.fidelity_of(item).name for item in listed],
                    )
                )

        with it("should document and list the same guidance slugs on every action CDD ships"):
            from harness.guidance_actions.guidance_actions import GUIDANCE_PARAMETER

            seen: list[str] = []
            for toolset_name, guidance_tools, listed, fidelities in self.shipped:
                expect(len(guidance_tools) > 0).to(equal(True))
                for name, docstring in guidance_tools:
                    expect(docstring).to(contain(GUIDANCE_PARAMETER))
                    seen.append(f"{toolset_name}.{name}")
                expect(listed).to(equal(["CleanEngineering", "Bdd"]))
                expect(fidelities).to(equal(["model", "behavior"]))
            expect(seen).to(contain("Render.render"))
            expect(seen).to(contain("Validate.validate"))
            expect(seen).to(contain("Validate.create_rule"))

        with it("should tell the agent on every action CDD ships to queue its instructions in an active agent queue"):
            from harness.guidance_actions.guidance_actions import QUEUE_INSTRUCTIONS

            told = [docstring for _, guidance_tools, _, _ in self.shipped for _, docstring in guidance_tools]
            expect([QUEUE_INSTRUCTIONS in docstring for docstring in told]).to(equal([True] * len(told)))

def _call_taking_action():
    """A guidance action with a tool that takes the call it serves, as any toolset's tool can."""
    from harness.agent_tools import agent_tool, agent_toolset
    from harness.guidance_actions import GuidanceAction

    @agent_toolset
    class CallTakingAction(GuidanceAction):
        @agent_tool
        def project_of_call(self, guidance: str = "", *, call) -> str:
            """The project of the call this tool serves."""
            return str(call.project)

    return CallTakingAction()


with description("a guidance action's tool that takes the call it serves"):
    with after.each:
        _close_projects()

    with before.each:
        self.project = _project()
        _open_session(self.project, "alpha")
        self.tool = _call_taking_action().tools["project_of_call"]

    with it("should leave the call out of the arguments a caller passes"):
        import inspect

        expect(list(inspect.signature(self.tool.callable).parameters)).to(equal(["guidance"]))

    with it("should be handed the call it answers"):
        expect(self.tool.answer(_call("stories-story-map", self.project))).to(equal(str(self.project)))

    with it("should publish the session a caller may name beside its own parameters, as a board command names its ticket's"):
        expect(self.tool.input_schema["properties"]).to(have_key("session"))

    with it("should require no session, so a call without one works in the chat's open session"):
        expect(self.tool.input_schema.get("required", [])).not_to(contain("session"))

    with it("should not pass the session to the tool's own callable"):
        expect(self.tool.parameter_schema.names).not_to(contain("session"))

    with it("should answer a call that names its session, without handing the session to the tool"):
        from harness.agent_tools.tool_call import ToolCall

        call = ToolCall({"guidance": "stories-story-map", "session": ".sessions/alpha/session.json"}, self.project)
        expect(self.tool.answer(call)).to(equal(str(self.project)))

    with it("should answer a call naming its session that the other lane's server handed over, as it answers one sent here"):
        from harness.agent_tools.tool_call import ToolCall

        sent = ToolCall({"guidance": "stories-story-map", "session": ".sessions/alpha/session.json"}, self.project).as_sent()
        expect(self.tool.answer(ToolCall.from_sent(sent, None))).to(equal(str(self.project)))


# The session's graph is built once from the files the action wrote, and every example only reads it.
with description("a guidance action that wrote files"):
    with after.all:
        _close_projects()

    with before.all:
        from space.session import Sessions
        from harness.guidance_actions import GuidanceAction

        self.project = _project()
        _open_session(self.project, "alpha")
        self.session = Sessions(self.project).current()
        self.written = self.project / "order.py"
        self.written.write_text("class Order:\n    pass\n", encoding="utf-8")
        GuidanceAction(session=self.session).files.wrote([self.written])

    with it("should refresh its session's graph with those files"):
        graph = self.session.graph
        classes = graph.practices.named("clean_engineering").reading.in_graph.nodes("OoadClass")
        expect([node.name for node in classes]).to(equal(["Order"]))

    with it("should work on the graph its session holds"):
        from harness.guidance_actions import GuidanceAction

        expect(GuidanceAction(session=self.session).graph).to(be(self.session.graph))


class _ReadsEverything:
    """The reads of a graph that a refresh of any file would change."""

    def holds_none_of(self, files) -> bool:
        return False


class _RecordingGraph:
    """A session's graph that records the call each refresh was made for, which says where the build runs."""

    def __init__(self) -> None:
        self.refreshed_for: list = []
        self.reads = _ReadsEverything()

    def refresh(self, paths, call) -> None:
        self.refreshed_for.append(call)


class _SessionWithGraph:
    """A session with no practices, whose graph records each refresh."""

    def __init__(self) -> None:
        self.graph = _RecordingGraph()
        self.practices = SimpleNamespace(every=[])


with description("an action started inside another that wrote files"):
    with before.each:
        from harness.agent_tools.tool_call import ToolCall, ToolRequest
        from cdd_guidance.actions.generate.generate import Generate

        self.session = _SessionWithGraph()
        self.call = ToolCall(request=ToolRequest(answers_a_chat=True))
        outer = Generate(session=self.session, call=self.call)
        outer._work_on("a plan in prose")
        outer._validate().files.wrote(["order.py"])

    # A call the server answers for a chat builds the graph in a worker; the inner action must hand on that same call.
    with it("should refresh the graph for the call the outer action was made for"):
        expect(self.session.graph.refreshed_for).to(equal([self.call]))


with description("two calls in one session on two fidelities of the same practice"):
    with after.each:
        _close_projects()

    with before.each:
        from harness.guidance_actions import GuidanceAction

        self.project = _project()
        _open_session(self.project, "alpha")
        served = GuidanceAction()
        self.story_map_call = served.for_call(_call("stories-story-map", self.project))
        self.practice = self.story_map_call.listed()[0]
        self.scenarios_call = served.for_call(_call("stories-scenarios", self.project))
        self.scenarios_call.listed()
        self.story_map = self.story_map_call.work.fidelity_of(self.practice)
        self.scenarios = self.scenarios_call.work.fidelity_of(self.practice)

    with it("should work on the one practice the session holds in both calls"):
        expect(self.scenarios_call.listed()[0]).to(be(self.practice))

    with it("should leave the practice at the fidelity it was made at"):
        expect(self.practice.fidelities.current.name).to(equal("story_map"))

    with it("should name the first call's own fidelity in the line it logs"):
        self.scenarios_call.run(lambda item: None, action="generate")
        self.story_map_call.run(lambda item: None, action="generate")
        last = (self.project / ".sessions" / "alpha" / "session.log").read_text(encoding="utf-8").splitlines()[-1]
        expect(last.split()[-3:-1]).to(equal(["story_map", "markdown"]))

    with it("should name the second call's own fidelity in the line it logs"):
        self.story_map_call.run(lambda item: None, action="generate")
        self.scenarios_call.run(lambda item: None, action="generate")
        last = (self.project / ".sessions" / "alpha" / "session.log").read_text(encoding="utf-8").splitlines()[-1]
        expect(last.split()[-3]).to(equal("scenarios"))

    with it("should give the first call its own fidelity's rules in its instructions"):
        expect(self.story_map.instructions).to(contain(self.story_map.rules.markdown.strip()))

    with it("should keep the second call's fidelity's rules out of the first call's instructions"):
        expect(self.story_map.instructions).not_to(contain(self.scenarios.rules.markdown.strip()))

    with it("should give the second call only its own fidelity's rules in its instructions"):
        expect(self.scenarios.instructions).not_to(contain(self.story_map.rules.markdown.strip()))

    with it("should check the first call's fidelity's rules and not the second's"):
        checked = self.story_map.checked_rule_collections
        expect([self.story_map.rules in checked, self.scenarios.rules in checked]).to(equal([True, False]))

    with it("should give each call its own fidelity's template"):
        expect(self.story_map.templates).not_to(equal(self.scenarios.templates))


with description("a fidelity's actions"):
    with after.each:
        _close_projects()

    with before.each:
        from space.session import Sessions

        self.project = _project()
        _open_session(self.project, "alpha")
        self.session = Sessions(self.project).current()
        self.fidelity = self.session.practices["stories"].guidance.fidelities["story_map"]

    with it("should list each action that works on a guidance"):
        expect(self.fidelity.actions.names).to(contain("generate", "validate", "render"))

    with it("should hold each action once"):
        expect(self.fidelity.actions.generate).to(be(self.fidelity.actions.generate))

    with it("should run an action on it in the format named, which the fidelity keeps"):
        self.fidelity.actions.generate(format="drawio")
        expect(self.fidelity.format).to(equal("drawio"))

    with it("should run the action in the session its practice works in"):
        self.fidelity.actions.generate(format="drawio")
        log = self.project / ".sessions" / "alpha" / "session.log"
        expect(log.read_text(encoding="utf-8")).to(contain("generate"))


with description("the guidance command a board sends"):
    with before.all:
        from harness.guidance_actions.guidance_actions import GuidanceCommand

        self.command = GuidanceCommand.from_guidance(
            "stories-story-map ux-ia session=.sessions/checkout/session.json overlays=lern_domain_driven format=drawio,markdown"
        )

    with it("should hold the guidance without the command's words"):
        expect(self.command.guidance).to(equal("stories-story-map ux-ia"))

    with it("should hold the session the command is for"):
        expect(self.command.session_file).to(equal(".sessions/checkout/session.json"))

    with it("should hold the overlays the command runs with"):
        expect(self.command.overlays).to(equal(("lern_domain_driven",)))

    with it("should hold the formats the command writes in"):
        expect(self.command.formats).to(equal(("drawio", "markdown")))

    with context("that names no overlay after its word"):
        with it("should name none, so the session keeps the overlays its ticket chose"):
            from harness.guidance_actions.guidance_actions import GuidanceCommand

            expect(GuidanceCommand.from_guidance("stories overlays=").overlays).to(equal(None))

    with context("that names none of the words"):
        with it("should leave the session's overlays as they are"):
            from harness.guidance_actions.guidance_actions import GuidanceCommand

            expect(GuidanceCommand.from_guidance("stories").overlays).to(equal(None))
