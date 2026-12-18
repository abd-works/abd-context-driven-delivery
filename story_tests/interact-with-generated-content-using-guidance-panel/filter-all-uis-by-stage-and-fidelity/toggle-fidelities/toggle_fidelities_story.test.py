from __future__ import annotations

from story_test import and_, background, but_, given, scenario, story, then, when

# Epic: Filter All UIs By Stage And Fidelity
# Orders: 0.9.2.2

# Story: Toggle Fidelities
# Actor: Person
# ^ ---
# ^ fidelity: [specification]
# ^ artifact: [story-scenarios]
# ^ format: md
# ^ section: body
# ^ ---
# | ### Evidence
# |
# | | Source | Note |
# | |--------|------|
# | | `.context/story-map.md`, Toggle Fidelities | replaces Select Fidelity and Select Several Fidelities, whose scenarios move here |
# | | `.context/story-map.md` before 5a3313a68, Select Fidelity | Observed: pressing a dot selects that fidelity; nothing is sent to the chat |
# | | `.context/story-map.md` before 5a3313a68, Select Several Fidelities | Observed (commit a585473e3): a press adds a fidelity to the selection or takes it out, and an action runs one command on every selected fidelity |
# | | `space/session/practices/.context/practices-model.md`, FidelitySessionOutput | `fidelity-session-output.select`: the fidelity shown in every window; selecting a fidelity of a stage not chosen chooses its stage too |
# | | `space/session/practices/guidance_selection.py` `commands_on` | one command for every fidelity selected, naming the session, so the chat works on them in one turn |
# |
# | Intended: the guidance selection derives its fidelities from the stages and practices today; selecting a fidelity of its own is `FidelitySessionOutput.select`, which the panel model adds.
with story("Toggle Fidelities"):
    with scenario("Select a fidelity"):
        with given("checkout-flow's [guidance selection](../../../space/session/practices/.context/practices-model.md#guidanceselection) has the stage Discovery chosen"):
            raise NotImplementedError
        with but_("no [fidelity](../../../space/session/practices/.context/practices-model.md#fidelitysessionoutput) selected"):
            raise NotImplementedError
        with when("the **Person** selects the fidelity ++story map++ in the guidance panel"):
            raise NotImplementedError
        with then("the guidance panel shows ++story map++ selected"):
            raise NotImplementedError
        with but_("nothing is sent to the chat"):
            raise NotImplementedError
    with scenario("Select a second fidelity for one command on both"):
        with given("checkout-flow's [guidance selection](../../../space/session/practices/.context/practices-model.md#guidanceselection) has the [fidelity](../../../space/session/practices/.context/practices-model.md#fidelitysessionoutput) ++story map++ selected"):
            raise NotImplementedError
        with when("the **Person** selects the fidelity ++bounded context++ too in the guidance panel"):
            raise NotImplementedError
        with then("the guidance panel shows ++story map++ and ++bounded context++ selected"):
            raise NotImplementedError
        with and_("the generate command reads */actions-generate stories-story-map ddd-bounded-context session=.sessions/checkout-flow/session.json*, with the formats chosen"):
            raise NotImplementedError
    with scenario("Take a fidelity out of the selection"):
        with given("checkout-flow's [guidance selection](../../../space/session/practices/.context/practices-model.md#guidanceselection) has the [fidelities](../../../space/session/practices/.context/practices-model.md#fidelitysessionoutput) ++story map++ and ++bounded context++ selected"):
            raise NotImplementedError
        with when("the **Person** takes ++bounded context++ out of the selection in the guidance panel"):
            raise NotImplementedError
        with then("the guidance panel shows only ++story map++ selected"):
            raise NotImplementedError
        with and_("the generate command names *stories-story-map* alone"):
            raise NotImplementedError
    with scenario("Selecting a fidelity of a stage not chosen chooses its stage"):
        with given("checkout-flow's [guidance selection](../../../space/session/practices/.context/practices-model.md#guidanceselection) has only the stage Discovery chosen"):
            raise NotImplementedError
        with when("the **Person** selects the [fidelity](../../../space/session/practices/.context/practices-model.md#fidelitysessionoutput) ++scenarios++ in the guidance panel"):
            raise NotImplementedError
        with then("the guidance panel shows the stages Discovery and Specification chosen"):
            raise NotImplementedError
        with and_("++scenarios++ selected"):
            raise NotImplementedError
    with scenario("Every open pane shows only the stages and fidelities chosen"):
        # examples: example-1, example-2, example-3, example-4
        # outline-examples: {"example-1": {"pane": "File Explorer", "what it shows": "the story map's files, *.context/story-map.md* and *.context/thin-slice.md*", "what it hides": "the scenario files and the domain model files"}, "example-2": {"pane": "Knowledge Graph app", "what it shows": "the epics, sub-epics, stories and increments", "what it hides": "the scenarios, steps and domain classes"}, "example-3": {"pane": "Story UI", "what it shows": "the epics, sub-epics and stories of the story map", "what it hides": "the scenarios and steps under the stories"}, "example-4": {"pane": "Content Viewer", "what it shows": "the rules of the story map as callouts beside *.context/story-map.md*", "what it hides": "the callouts of other fidelities' rules"}}
        with given("the File Explorer, the Knowledge Graph app, the Story UI and the Content Viewer are open under the guidance panel"):
            raise NotImplementedError
        with and_("checkout-flow's [guidance selection](../../../space/session/practices/.context/practices-model.md#guidanceselection) has the stages Discovery and Specification chosen"):
            raise NotImplementedError
        with when("the **Person** turns the stage Specification off in the guidance panel"):
            raise NotImplementedError
        with then("within a second the {pane} shows {what it shows}"):
            raise NotImplementedError
        with but_("it shows {what it hides}"):
            raise NotImplementedError
    with scenario("A stage turned off leaves every open pane"):
        with given("the File Explorer, the Knowledge Graph app and the Story UI are open under the guidance panel"):
            raise NotImplementedError
        with and_("checkout-flow's [guidance selection](../../../space/session/practices/.context/practices-model.md#guidanceselection) has the stages Discovery and Specification chosen"):
            raise NotImplementedError
        with when("the **Person** turns Specification off in the guidance panel"):
            raise NotImplementedError
        with then("within a second none of the three panes shows a file, node or scenario of a Specification fidelity"):
            raise NotImplementedError
    with scenario("Offer a switch for each stage and practice and none for a fidelity"):
        with given("checkout-flow's [guidance selection](../../../space/session/practices/.context/practices-model.md#guidanceselection) has the stage Discovery chosen, with Stories and DDD on"):
            raise NotImplementedError
        with when("the **Person** opens the guidance page on checkout-flow"):
            raise NotImplementedError
        with then("the guidance panel draws a switch for each stage, Discovery, Specification, Implementation and Hardening, and one for each practice"):
            raise NotImplementedError
        with but_("no switch for a fidelity, since a stage and a practice together name each fidelity"):
            raise NotImplementedError
        with and_("the fidelities that count are ++story map++ and ++bounded context++, those Discovery names of Stories and DDD"):
            raise NotImplementedError
    with scenario("Choosing a stage adds its fidelities to every action"):
        with given("checkout-flow's [guidance selection](../../../space/session/practices/.context/practices-model.md#guidanceselection) has the stage Discovery chosen, with Stories and DDD on"):
            raise NotImplementedError
        with when("the **Person** chooses the stage Specification too in the guidance panel"):
            raise NotImplementedError
        with then("the fidelities that count are ++story map++, ++bounded context++, ++scenarios++ and ++domain model++"):
            raise NotImplementedError
        with and_("the generate command reads */actions-generate stories-story-map ddd-bounded-context stories-scenarios ddd-model session=.sessions/checkout-flow/session.json*, with the formats chosen"):
            raise NotImplementedError
    with scenario("Turning a practice off takes its fidelities out of every action"):
        with given("checkout-flow's [guidance selection](../../../space/session/practices/.context/practices-model.md#guidanceselection) has the stages Discovery and Specification chosen, with Stories and DDD on"):
            raise NotImplementedError
        with when("the **Person** turns DDD off in the guidance panel"):
            raise NotImplementedError
        with then("the fidelities that count are ++story map++ and ++scenarios++"):
            raise NotImplementedError
        with and_("the generate command names *stories-story-map stories-scenarios* alone"):
            raise NotImplementedError
    with scenario("Refuse a fidelity chosen on its own"):
        with given("checkout-flow's [guidance selection](../../../space/session/practices/.context/practices-model.md#guidanceselection) has the stage Discovery chosen, with Stories and DDD on"):
            raise NotImplementedError
        with when("the **Person** has a chat choose the fidelity ++story map++ on its own in checkout-flow's guidance selection"):
            raise NotImplementedError
        with then("the guidance selection refuses it, naming the parts it takes: stage, practice, format, master, files, rules, rule and cross_file"):
            raise NotImplementedError
        with and_("it still counts ++story map++ and ++bounded context++, its version unchanged"):
            raise NotImplementedError
