# ---
# fidelity: [specification]
# artifact: [story-scenarios]
# format: py
# ---
#
# Deliver Work With Overlays, as GWT structure only: the acceptance tests fill each step.
# Generated from the markdown beside it, which holds the domain terms, the evidence, the examples,
# and which scenarios are Observed and which Intended.

from __future__ import annotations

from expects import contain, equal, expect, raise_error

import cdd_guidance.patterns  # noqa: F401 - registers the patterns CDD ships
from cdd_guidance.actions.diagnose.diagnose import Diagnose
from cdd_guidance.actions.generate.generate import Generate
from cdd_guidance.actions.grill_context.grill_context import GrillContext
from cdd_guidance.actions.iterate.iterate import Iterate
from cdd_guidance.actions.satisfy.satisfy import Satisfy
from cdd_guidance.actions.sketch.sketch import Sketch
from harness.agent_tools.tool_call import ToolCall
from harness.guidance_actions.guidance_actions import OverlaysDisagree
from harness.guidance_actions.spec_support.action_calls import ARCHITECTURE, FIDELITIES, answered, overlays_of, project_with_session
from harness.graph.pattern_overlays import NotAPatternError
from story_test import and_, given, scenario, story, then, when


with story("Select Pattern Overlays For Session"):
    with scenario("Choose the overlays a command names"):
        with given("checkout-flow's session overlays none"):
            pass
        with when("Claude Code generates stories-acceptance-tests with overlays=lern_domain_driven,mern_domain_driven"):
            pass
        with then("checkout-flow's session overlays lern_domain_driven and mern_domain_driven"):
            pass
        with and_("checkout-flow's session.json keeps both among its overlays"):
            pass
    with scenario("Keep the session's overlays when a command names none"):
        with given("checkout-flow's session overlays lern_domain_driven"):
            pass
        with when("Claude Code generates stories-acceptance-tests with no overlays word"):
            pass
        with then("checkout-flow's session still overlays lern_domain_driven"):
            pass
    with scenario("Keep the session's overlays when the overlays word is empty"):
        with given("checkout-flow's session overlays lern_domain_driven"):
            pass
        with when("Claude Code generates stories-acceptance-tests with overlays="):
            pass
        with then("checkout-flow's session still overlays lern_domain_driven"):
            pass
    with scenario("Choose a guidance overlay beside a stack pattern"):
        with given("checkout-flow's session overlays none"):
            pass
        with when("Claude Code generates bdd-development with overlays=lern_domain_driven,tdd"):
            pass
        with then("checkout-flow's session overlays lern_domain_driven and tdd"):
            pass

with story("Decorate Practice Fidelity With Overlay Guidance"):
    with scenario("Decorate each fidelity the overlay names"):
        with given("the tdd overlay names clean-engineering-code, stories-acceptance-tests and bdd-development as its decorated fidelities"):
            pass
        with when("the cdd server registers the tdd overlay"):
            pass
        with then("clean-engineering-code, stories-acceptance-tests and bdd-development each list tdd among their overlays"):
            pass
        with and_("the Agent goes on to Inject Overlay Guidance Into Fidelity Instructions"):
            pass
    with scenario("Leave a fidelity the overlay does not name undecorated"):
        with given("the tdd overlay names clean-engineering-code, stories-acceptance-tests and bdd-development as its decorated fidelities"):
            pass
        with when("the cdd server registers the tdd overlay"):
            pass
        with then("stories-story-map lists no overlay"):
            pass

with story("Inject Overlay Guidance Into Fidelity Instructions"):
    with scenario("Add a decorating overlay's guidance to the fidelity instructions"):
        with given("checkout-flow's session overlays tdd"):
            pass
        with when("the Agent loads the stories-acceptance-tests instructions"):
            pass
        with then("the instructions hold the tdd overlay's guidance after the practice's rules"):
            pass
        with and_("they name tdd as the overlay it comes from"):
            pass
    with scenario("Leave out an overlay that does not decorate the fidelity"):
        with given("checkout-flow's session overlays tdd"):
            pass
        with when("the Agent loads the stories-story-map instructions"):
            pass
        with then("the instructions hold no tdd guidance"):
            pass
    with scenario("Load the practice's words alone with no overlay chosen"):
        with given("checkout-flow's session overlays none"):
            pass
        with when("the Agent loads the bdd-development instructions"):
            pass
        with then("the instructions hold BDD's guidance and rules and name no overlay"):
            pass

with story("Generate With Overlay Rules"):
    with scenario("Add each chosen overlay's shared rules when generating"):
        with given("checkout-flow's session overlays lern_domain_driven and mern_domain_driven"):
            pass
        with when("the Agent generates stories-acceptance-tests"):
            pass
        with then("the instructions hold a Pattern overlay: lern_domain_driven section with its overlay shared rules"):
            pass
        with and_("they hold a Pattern overlay: mern_domain_driven section with its shared rules"):
            pass
    with scenario("Generate with no overlay chosen"):
        with given("checkout-flow's session overlays none"):
            pass
        with when("the Agent generates stories-acceptance-tests"):
            pass
        with then("the instructions name no pattern overlay"):
            pass
    with scenario("Add an overlay's rules only to a fidelity it decorates"):
        with given("checkout-flow's session overlays tdd"):
            pass
        with when("the Agent generates stories-story-map"):
            pass
        with then("the instructions hold no tdd rules"):
            pass
        with when("the Agent generates bdd-development"):
            pass
        with then("the instructions hold the tdd overlay's rules"):
            pass
    with scenario("Hold the agent to the overlays a command sends beside its guidance list"):
        with given("checkout-flow's session overlays none"):
            self.project, _, self.session_file = project_with_session()
        with when("the Agent generates the guidance list stories-acceptance-tests and clean-engineering-code, sending the session and overlays cdd_architecture as arguments of their own"):
            self.answer = answered(self.project, Generate, Generate.generate, {"guidance": FIDELITIES, "session": self.session_file, "overlays": "cdd_architecture"})
        with then("the instructions hold a Pattern overlay: cdd_architecture section with its shared rules"):
            expect(self.answer).to(contain(ARCHITECTURE))
        with and_("checkout-flow's session overlays cdd_architecture"):
            expect(overlays_of(self.project)).to(equal(["cdd_architecture"]))
    with scenario("Read the command's words in each guidance the agent lists"):
        with given("checkout-flow's session overlays none"):
            self.project, _, self.session_file = project_with_session()
        with when("the Agent generates a guidance list whose entries are stories-acceptance-tests and clean-engineering-code, each followed by overlays=cdd_architecture and the session word"):
            self.guidance = [f"{name} overlays=cdd_architecture session={self.session_file}" for name in FIDELITIES]
            self.answer = answered(self.project, Generate, Generate.generate, {"guidance": self.guidance})
        with then("generate works on stories-acceptance-tests and clean-engineering-code"):
            generate = Generate().for_call(ToolCall({"guidance": self.guidance}, self.project))
            expect([item.slug for item in generate.listed()]).to(equal(["stories", "clean-engineering"]))
        with and_("the instructions hold a Pattern overlay: cdd_architecture section with its shared rules"):
            expect(self.answer).to(contain(ARCHITECTURE))
    with scenario("Refuse an overlay no pattern of the project has"):
        with given("checkout-flow's session overlays none"):
            self.project, _, self.session_file = project_with_session()
        with when("the Agent generates stories-acceptance-tests sending overlays cdd_architectur"):
            self.call = ToolCall({"guidance": FIDELITIES, "session": self.session_file, "overlays": "cdd_architectur"}, self.project)
        with then("the call is refused, naming the patterns the project works with"):
            expect(lambda: Generate().for_call(self.call)).to(raise_error(NotAPatternError, contain("the patterns are", "cdd_architecture")))
        with and_("checkout-flow's session still overlays none"):
            expect(overlays_of(self.project)).to(equal([]))
    with scenario("Hold each action's agent to the overlays the ticket chose"):
        with given("checkout-flow's session overlays cdd_architecture, chosen on its ticket"):
            self.project, session, self.session_file = project_with_session()
            session.pattern_overlays.choose(["cdd_architecture"])
        with when("the Agent satisfies, iterates, sketches, grills or diagnoses stories-acceptance-tests with no overlays word"):
            arguments = {"guidance": FIDELITIES, "session": self.session_file}
            self.answers = [answered(self.project, action, recipe, arguments) for action, recipe in ((Satisfy, Satisfy.satisfy), (Iterate, Iterate.iterate), (Sketch, Sketch.sketch), (GrillContext, GrillContext.grill))]
            self.answers.append(str(Diagnose().tools["diagnose"].answer(ToolCall(arguments, self.project))))
        with then("the instructions hold a Pattern overlay: cdd_architecture section with its shared rules"):
            expect([ARCHITECTURE in answer for answer in self.answers]).to(equal([True] * 5))
    with scenario("Keep the ticket's overlays when the overlays value holds no name"):
        with given("checkout-flow's session overlays cdd_architecture, chosen on its ticket"):
            self.project, session, self.session_file = project_with_session()
            session.pattern_overlays.choose(["cdd_architecture"])
        with when("the Agent generates stories-acceptance-tests sending an overlays value that is empty or only spaces, as an argument or typed as overlays="):
            sent = [{"guidance": FIDELITIES, "session": self.session_file, "overlays": value} for value in ("", "  , ")]
            sent.append({"guidance": f"{' '.join(FIDELITIES)} session={self.session_file} overlays="})
            self.answers = [answered(self.project, Generate, Generate.generate, arguments) for arguments in sent]
        with then("the instructions hold a Pattern overlay: cdd_architecture section with its shared rules"):
            expect([ARCHITECTURE in answer for answer in self.answers]).to(equal([True] * 3))
        with and_("checkout-flow's session still overlays cdd_architecture"):
            expect(overlays_of(self.project)).to(equal(["cdd_architecture"]))
    with scenario("Refuse a typed overlays word the overlays argument contradicts"):
        with given("checkout-flow's session overlays none"):
            self.project, _, self.session_file = project_with_session()
        with when("the Agent generates stories-acceptance-tests typed with overlays=lern_domain_driven, sending overlays cdd_architecture as an argument"):
            guidance = f"{' '.join(FIDELITIES)} session={self.session_file} overlays=lern_domain_driven"
            self.call = ToolCall({"guidance": guidance, "overlays": "cdd_architecture"}, self.project)
        with then("the call is refused, naming lern_domain_driven and cdd_architecture"):
            expect(lambda: Generate().for_call(self.call)).to(raise_error(OverlaysDisagree, contain("lern_domain_driven", "cdd_architecture")))
        with and_("checkout-flow's session still overlays none"):
            expect(overlays_of(self.project)).to(equal([]))

with story("Validate With Overlay Rules"):
    with scenario("Judge the work against the overlays it was generated with"):
        with given("checkout-flow's acceptance tests were generated with lern_domain_driven"):
            pass
        with when("the Agent validates stories-acceptance-tests on those tests"):
            pass
        with then("the report asks to judge the work against the lern_domain_driven shared rules too"):
            pass
    with scenario("Validate with no overlay chosen"):
        with given("checkout-flow's session overlays none"):
            pass
        with when("the Agent validates stories-acceptance-tests"):
            pass
        with then("the report names no pattern overlay"):
            pass
    with scenario("Judge an overlay's rules only on a fidelity it decorates"):
        with given("checkout-flow's session overlays tdd"):
            pass
        with when("the Agent validates stories-story-map"):
            pass
        with then("the report judges no tdd rules"):
            pass
        with when("the Agent validates bdd-development"):
            pass
        with then("the report judges the work against the tdd overlay's rules too"):
            pass
