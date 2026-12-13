"""The walk of a story canvas's screens, without rendering: the values a step names, whether a screen's text shows
them, and the report the walk writes."""

from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.story_map import Epic, Scenario, Step, StepType, Story, StoryMap
from cdd_guidance.practices.ux.model.claude_design.fixtures.graph_canvas import GraphCanvas
from cdd_guidance.practices.ux.model.nodes import Screen
from cdd_guidance.practices.ux.model.ux_map import UxMap
from harness.design_canvas.versions import CanvasVersions
from cdd_guidance.practices.ux.model.claude_design.canvas_explorer import ExplorerScenario, PlayedScenario
from cdd_guidance.practices.ux.model.claude_design.screen_walk import (
    ScreenWalkReport,
    ShownText,
    StepValues,
    ScreenDifference,
    StillAction,
    UnchangingPlay,
    StoryCanvasWalk,
    WalkedStep,
    _checked,
    _still_actions,
    _unchanging_plays,
    _Stop,
)
from space.session.spec_support.spec_folders import SPEC_FOLDERS


def _written(text: str) -> list:
    return [value.written for value in StepValues(text).values]


with description("the values a step names") as self:
    with it("should take each quoted value"):
        expect(_written('the cart shows "Line 1 · Atlas" and “Line 2 · Ace”')).to(equal(['"Line 1 · Atlas"', '"Line 2 · Ace"']))

    with it("should take each dollar amount"):
        expect(_written("the total is $346/mo, and the first bill −$15 after a $1,000 deposit")).to(equal(["$346", "$15", "$1,000"]))

    with it("should take a code written in capitals with digits, and leave capital words such as SIM alone"):
        expect(_written("the Customer applies ALL10 to the SIM and ID")).to(equal(["ALL10"]))

    with it("should take a phone number whole"):
        expect(_written("the Customer ports +1 (441) 555-0106 to Paradise")).to(equal(["+1 (441) 555-0106"]))

    with it("should take a number of four or more digits, such as a validation code"):
        expect(_written("the Customer enters the code 123456")).to(equal(["123456"]))

    with it("should read through the markup a story map marks terms with"):
        expect(_written("the **Customer** enters ++voucher++ ++ALL10++ for *$10 off*")).to(equal(["ALL10", "$10"]))

    with it("should take a value inside quotes once"):
        expect(_written('the message reads "Pay $25 with TRAVEL25"')).to(equal(['"Pay $25 with TRAVEL25"']))

    with it("should name nothing in a step without values"):
        expect(_written("the Customer opens the catalog")).to(equal([]))

    with it("should take each example value its row fills into the step, whatever its shape, and a value inside one once"):
        values = StepValues("the details show smdp.sandbox.example and LPA:1$smdp.sandbox.example$ESIM-4415550108",
                            ("smdp.sandbox.example", "LPA:1$smdp.sandbox.example$ESIM-4415550108")).values
        expect([(value.written, value.kind) for value in values]).to(equal([
            ("smdp.sandbox.example", "example"), ("LPA:1$smdp.sandbox.example$ESIM-4415550108", "example")]))


with description("a step that names its outline row's example values") as self:
    with before.each:
        outline = ExplorerScenario("Install Esim", "Show the install details", False, "order-result",
                                   ("When the Customer chooses the eSIM of line 4415550108",
                                    "Then the details show the SM-DP+ address {address} and the activation code {code}"), ("when", "then"),
                                   (("Alice", {"address": "smdp.sandbox.example", "code": "LPA:1$smdp.sandbox.example$ESIM-4415550108"}),))
        self.stop = _Stop(outline.played()[0], None, 1)

    with it("should list as missing each example value the screen does not show, so no step passes on values it never looked for"):
        checked = _checked(self.stop, {"text": "Line 4415550108\nLoading the install details"})[0]
        expect((checked.found, checked.missing)).to(equal(([], ["smdp.sandbox.example", "LPA:1$smdp.sandbox.example$ESIM-4415550108"])))

    with it("should hand the screen the row's values by column, as the story explorer does, so the screen draws the row it plays"):
        expect(self.stop.props["example"]).to(equal({"address": "smdp.sandbox.example", "code": "LPA:1$smdp.sandbox.example$ESIM-4415550108"}))

    with it("should find each example value the screen shows"):
        checked = _checked(self.stop, {"text": "SM-DP+ smdp.sandbox.example\nActivation code LPA:1$smdp.sandbox.example$ESIM-4415550108"})[0]
        expect((checked.found, checked.missing)).to(equal((["smdp.sandbox.example", "LPA:1$smdp.sandbox.example$ESIM-4415550108"], [])))


with description("the text a screen shows") as self:
    with before.each:
        self.shown = ShownText("Line 1 · Atlas $193/mo\nVoucher all10 applied\nCall +1 (441) 555-0106 or 4415550199")

    with it("should show a quoted value however its case and spaces are written"):
        expect(self.shown.shows(StepValues('"line 1 ·  atlas"').values[0])).to(equal(True))

    with it("should show a dollar amount the screen writes with a suffix"):
        expect(self.shown.shows(StepValues("$193").values[0])).to(equal(True))

    with it("should show an amount drawn right after another, as a struck-through price is"):
        expect(ShownText("$449$434/mo").shows(StepValues("$434").values[0])).to(equal(True))

    with it("should show an amount whose currency sign the screen draws apart"):
        expect(ShownText("$ 0 /mo").shows(StepValues("$0/mo").values[0])).to(equal(True))

    with it("should show a quoted line the screen draws across several elements"):
        expect(ShownText("Voucher TRAVEL25\nfirst bill only\n−$25").shows(StepValues('"Voucher TRAVEL25, first bill only, −$25"').values[0])).to(equal(True))

    with it("should not take a longer amount for a shorter one"):
        expect(ShownText("$1930/mo").shows(StepValues("$193").values[0])).to(equal(False))

    with it("should show a phone number written with other separators"):
        expect(self.shown.shows(StepValues("+1 441 555 0199").values[0])).to(equal(True))

    with it("should leave out a value the screen does not show"):
        expect(self.shown.shows(StepValues("HELLO5").values[0])).to(equal(False))


with description("a walk's report") as self:
    with before.each:
        self.report = ScreenWalkReport([
            WalkedStep("Apply Voucher", "Apply a voucher", "apply-voucher", "When the Customer applies ALL10", ["ALL10"], []),
            WalkedStep("Apply Voucher", "Apply a voucher", "apply-voucher", "Then the total is $346/mo", [], ["$346"]),
        ])

    with it("should name each value left out by story, scenario, and value"):
        expect(self.report.misses).to(equal(["Apply Voucher › Apply a voucher › $346"]))

    with it("should write a table with a line for each step it walked"):
        expect(self.report.markdown()).to(contain("| Apply Voucher › Apply a voucher | apply-voucher | Then the total is $346/mo |  | $346 |"))

    with context("of a screen that did not render"):
        with it("should name the screen as left out, with why"):
            report = ScreenWalkReport([WalkedStep("Pay", "Pay by card", "pay", "Then the order is paid", [], [], "PMLApp is not defined")])
            expect((report.misses, report.markdown())).to(equal((
                ["Pay › Pay by card › (screen did not render)"],
                "| Story › Scenario | Screen | Step | Found | Missing |\n| --- | --- | --- | --- | --- |\n"
                "| Pay › Pay by card | pay | Then the order is paid |  | (screen did not render: PMLApp is not defined) |\n",
            )))


with description("a walk's report of the warnings its screens gave while they rendered") as self:
    with before.each:
        self.report = ScreenWalkReport([], warnings=['Canvas fixtures: story "Order Plan" not loaded Error: Story registry: unknown story "Order Plan"'])

    with it("should keep each warning, so the cause of an empty screen is named"):
        expect(self.report.warnings).to(equal(['Canvas fixtures: story "Order Plan" not loaded Error: Story registry: unknown story "Order Plan"']))

    with it("should list the warnings in walk.md"):
        expect(self.report.markdown()).to(contain('- Canvas fixtures: story "Order Plan" not loaded Error: Story registry: unknown story "Order Plan"'))

    with it("should not count a warning as a value left out"):
        expect(self.report.misses).to(equal([]))

def _stills(groups: list, texts: list, played: str = "") -> list:
    """The actions the walk finds leave the screen as it was, for a scenario of groups rendered to texts."""
    scenario = ExplorerScenario("Enter Validation Code", "Enter the code", False, "enter-code", tuple(groups))
    play = PlayedScenario(scenario, played or scenario.name, tuple(groups))
    stops = [_Stop(play, None, index) for index in range(len(groups))]
    return [still.step for still in _still_actions(stops, [{"text": text} for text in texts])]


with description("the walk's check that each action changes its screen") as self:
    with it("should pass an action whose outcome the screen shows differently"):
        expect(_stills(["Given a code was sent\nWhen the Customer opens the code screen", "Then the code is asked for\nWhen the Customer enters 123456", "Then the account is verified"],
                       ["Code", "Code ______", "Verified"])).to(equal([]))

    with it("should count a scenario's first action, right after its Givens, as a change, since it is compared with the screen its Givens leave showing"):
        expect(_stills(["Given a code was sent\nWhen the Customer opens the code screen", "Then the code is asked for\nWhen the Customer enters 123456", "Then the account is verified"],
                       ["Code", "Code", "Verified"])).to(equal([]))

    with it("should check a first action that follows an outcome against the group before it"):
        expect(_stills(["Then the code is asked for\nWhen the Customer enters 123456", "Then the account is verified\nWhen the Customer signs out",
                        "Then the sign-in page shows"], ["Code", "Code", "Signed out"])).to(equal(["When the Customer enters 123456"]))

    with it("should name a later action after which the screen shows what it showed before"):
        expect(_stills(["Given a code was sent\nWhen the Customer opens the code screen", "Then the code is asked for\nWhen the Customer enters 123456", "Then the account is verified"],
                       ["Empty", "Code", "Code"])).to(equal(["When the Customer enters 123456"]))

    with it("should name a later action whose scenario has one state for all its steps"):
        expect(_stills(["Given a code was sent\nWhen the Customer opens the code screen\nThen the code is asked for\nWhen the Customer enters 123456\nThen the account is verified"],
                       ["Verified"])).to(equal(["When the Customer enters 123456"]))

    with it("should compare an action inside a step group, followed by its outcome, with the group before it"):
        groups = ["Given a code was sent\nWhen the Customer opens the screen",
                  "Then the code is asked for\nWhen the Customer enters 123456\nThen the account is verified\nWhen the Customer signs out",
                  "Then the sign-in page shows"]
        expect((_stills(groups, ["Empty", "Verified", "Out"]), _stills(groups, ["Same", "Same", "Out"]))).to(
            equal(([], ["When the Customer enters 123456"])))

    with it("should name an outline's row by the name the screen loads it by"):
        scenario = ExplorerScenario("Enter Validation Code", "Enter a wrong code", False, "enter-code",
                                    ("Given a code\nWhen the Customer opens the code screen\nThen the code is asked for\nWhen the Customer enters {code}",))
        stop = _Stop(PlayedScenario(scenario, "Enter a wrong code: 999999",
                                    ("Given a code\nWhen the Customer opens the code screen\nThen the code is asked for\nWhen the Customer enters 999999",)), None, 0)
        expect([still.miss for still in _still_actions([stop], [{"text": "Code"}])]).to(
            equal(["Enter Validation Code › Enter a wrong code: 999999 › (screen stays as it was after): When the Customer enters 999999"]))

    with it("should check each row of an outline on its own when two rows are played by one name"):
        groups = ("Given a code\nWhen the Customer opens the code screen", "Then the code is asked for\nWhen the Customer enters 1", "Then it is refused")
        scenario = ExplorerScenario("Enter Validation Code", "Enter a wrong code", False, "enter-code", groups)
        play = PlayedScenario(scenario, "Enter a wrong code: ${row.code}", groups)
        stops = [_Stop(play, None, index, row) for row in (0, 1) for index in range(len(groups))]
        expect([still.step for still in _still_actions(stops, [{"text": text} for text in ("Code", "Code", "Refused", "Empty", "Code", "Code")])]).to(
            equal(["When the Customer enters 1"]))


# Card 1a452b144575: 166 plays on 53 stories showed the same screen at every step, and the walk reported none of them,
# since it counts each scenario's first action as a change.
def _unchanging(groups: list, texts: list) -> list:
    """The plays the walk finds show the same screen at every step, for a scenario of groups rendered to texts."""
    scenario = ExplorerScenario("Enter Validation Code", "Enter the code", False, "enter-code", tuple(groups))
    stops = [_Stop(scenario.played()[0], None, index) for index in range(len(groups))]
    return [play.miss for play in _unchanging_plays(stops, [{"text": text} for text in texts])]


with description("the walk's check that each play changes its screen") as self:
    with it("should name a play whose only action, right after its Givens, leaves the screen the same at every step"):
        expect(_unchanging(["Given a code was sent\nWhen the Customer opens the code screen", "Then the code is asked for"], ["Code", "Code"])).to(
            equal(["Enter Validation Code › Enter the code › (screen is the same at every step)"]))

    with it("should name a play of several actions whose screen is the same at every step once, not each action"):
        groups = ["Given a code was sent\nWhen the Customer opens the code screen", "Then the code is asked for\nWhen the Customer enters 123456", "Then the account is verified"]
        expect((_unchanging(groups, ["Code", "Code", "Code"]), _stills(groups, ["Code", "Code", "Code"]))).to(
            equal((["Enter Validation Code › Enter the code › (screen is the same at every step)"], [])))

    with it("should pass a play whose screen changes at one step"):
        expect(_unchanging(["Given a code was sent\nWhen the Customer opens the code screen", "Then the code is asked for"], ["Empty", "Code"])).to(equal([]))

    with it("should pass a play the explorer lists as one step group, which has no other step to compare"):
        expect(_unchanging(["Given a code was sent\nWhen the Customer opens the code screen\nThen the code is asked for"], ["Code"])).to(equal([]))

    with it("should leave a play a screen did not render to the value check"):
        scenario = ExplorerScenario("Enter Validation Code", "Enter the code", False, "enter-code", ("When the Customer opens it", "Then it opens"))
        stops = [_Stop(scenario.played()[0], None, index) for index in range(2)]
        expect(_unchanging_plays(stops, [{"error": "flow is not defined"}, {"error": "flow is not defined"}])).to(equal([]))


with description("a walk's report of plays whose screen is the same at every step") as self:
    with before.each:
        self.report = ScreenWalkReport([], unchanging=[UnchangingPlay("Enter Validation Code", "Enter the code", "enter-code")])

    with it("should name each as a miss, so publishing refuses it unless the person accepts it by name"):
        expect(self.report.misses).to(equal(["Enter Validation Code › Enter the code › (screen is the same at every step)"]))

    with it("should list each in walk.md under why it matters"):
        expect(self.report.markdown()).to(contain("Plays whose screen is the same at every step, so a reader who steps through the scenario sees nothing happen:\n\n"
                                                  "| Story › Scenario | Screen |\n| --- | --- |\n| Enter Validation Code › Enter the code | enter-code |"))


with description("a walk's report of actions that leave the screen as it was") as self:
    with it("should name each as a miss, so publishing refuses it unless the person accepts it by name"):
        report = ScreenWalkReport([], [StillAction("Enter Validation Code", "Enter the code", "enter-code", "When the Customer enters 123456")])
        expect(report.misses).to(equal(["Enter Validation Code › Enter the code › (screen stays as it was after): When the Customer enters 123456"]))

    with it("should list each in walk.md under why it matters"):
        report = ScreenWalkReport([], [StillAction("Enter Validation Code", "Enter the code", "enter-code", "When the Customer enters 123456")])
        expect(report.markdown()).to(contain("| Enter Validation Code › Enter the code | enter-code | When the Customer enters 123456 |"))


with description("an outline the explorer lists with its Examples table") as self:
    with before.each:
        self.outline = ExplorerScenario("Create Credentials", "Enter Invalid credentials", False, "create-credentials",
                                        ("Given the Customer has entered {example}\nWhen the Customer registers", "Then the {message} message is shown"),
                                        ("when", "then"),
                                        (("missing email", {"example": "missing email", "message": "email required"}),
                                         ("password missing letters", {"example": "password missing letters", "message": "password rule"})))

    with it("should play each row, by the name the fixtures bundle gives it, with that row's values in its steps"):
        expect([(played.name, played.groups[1]) for played in self.outline.played()]).to(equal([
            ("Enter Invalid credentials: missing email", "Then the email required message is shown"),
            ("Enter Invalid credentials: password missing letters", "Then the password rule message is shown"),
        ]))

    with it("should name a row of an outline named with a placeholder by the outline's name with the row's value in it"):
        outline = ExplorerScenario("Add Line To Cart", "Add a line with ${plan}", False, "cart", ("When the Customer adds ${plan}",), ("when",),
                                   (("Atlas", {"plan": "Atlas"}),))
        expect([played.name for played in outline.played()]).to(equal(["Add a line with Atlas"]))

    with it("should read a placeholder the story test writes as row.<column>, or row.<column>.example, as that column"):
        rows = (("short", {"example": "short", "ICCID": "too short ICCID"}), ("long", {"example": "long", "ICCID": "too long ICCID"}))
        by_example = ExplorerScenario("Enter Existing Sim", "Apply a voucher to one line: ${row.example}", False, "sim", (), (), rows)
        by_column = ExplorerScenario("Enter Existing Sim", "ICCID is rejected: ${row.ICCID.example}", False, "sim", (), (), rows)
        expect([played.name for played in [*by_example.played(), *by_column.played()]]).to(equal([
            "Apply a voucher to one line: short", "Apply a voucher to one line: long",
            "ICCID is rejected: too short ICCID", "ICCID is rejected: too long ICCID",
        ]))

    with it("should leave a placeholder that names no column as written, never matching a column by its letters"):
        rows = (("short", {"example": "short", "ICCID": "too short ICCID"}),)
        lettered = ExplorerScenario("Enter Existing Sim", "ICCID is rejected: ${row.iccid.example}", False, "sim", (), (), rows)
        expect([played.name for played in lettered.played()]).to(equal(["ICCID is rejected: ${row.iccid.example}"]))

    with it("should play a scenario that is no outline as itself"):
        plain = ExplorerScenario("Add Line To Cart", "Add one more line", False, "cart", ("When the Customer adds Ace",))
        expect([(played.name, played.groups) for played in plain.played()]).to(equal([("Add one more line", ("When the Customer adds Ace",))]))


with description("a production view's text beside its prototype's") as self:
    with before.each:
        scenario = ExplorerScenario("View Cart", "View the cart", False, "view-cart", ("When the Customer opens the cart",))
        self.stop = _Stop(scenario.played()[0], None, 0)

    with it("should find no difference when both show the same lines"):
        expect(ScreenDifference.of(self.stop, {"text": "Cart\nAtlas  $193"}, {"text": "Cart\nAtlas $193\n"})).to(equal(None))

    with it("should name the lines only each shows"):
        found = ScreenDifference.of(self.stop, {"text": "Cart\nAtlas $193"}, {"text": "Your cart\nAtlas $193"})
        expect((found.only_in_production, found.only_in_prototype, found.step)).to(equal((("Cart",), ("Your cart",), "When the Customer opens the cart")))

    with it("should say why when the prototype does not draw"):
        found = ScreenDifference.of(self.stop, {"text": "Cart"}, {"error": "flow is not defined"})
        expect(found.prototype_text).to(equal("(the prototype did not draw: flow is not defined)"))

    with it("should be listed in walk.md without stopping the publish"):
        report = ScreenWalkReport([], [], [ScreenDifference("View Cart", "View the cart", "view-cart", "When the Customer opens the cart", ("Cart",), ("Your cart",))])
        expect((report.misses, "| View Cart › View the cart | view-cart | When the Customer opens the cart | Cart | Your cart |" in report.markdown())).to(equal(([], True)))

    with it("should check each play of a scenario on its own when the screen plays one scenario twice"):
        groups = ("Given a plan\nWhen the Customer opens the review", "Then the plan is shown\nWhen the Customer keeps it", "Then the plan stays")
        scenario = ExplorerScenario("Change Subscription Plan", "Keep current plan from review", False, "review", groups)
        stops = [_Stop(scenario.played()[0], None, index) for _ in (0, 1) for index in range(len(groups))]
        expect([still.step for still in _still_actions(stops, [{"text": text} for text in ("Plan", "Plan", "Kept", "Empty", "Plan", "Plan")])]).to(
            equal(["When the Customer keeps it"]))


def _cart_map(epic_name: str) -> StoryMap:
    """The story Add Line To Cart, under the epic epic_name, holding the scenario View the cart."""
    story_map = StoryMap()
    epic = Epic(epic_name, 1)
    story = Story("Add Line To Cart", 1)
    scenario = Scenario("View the cart", 1)
    scenario.steps.append(Step("the Customer views the cart", StepType.WHEN, 1))
    story.scenarios.append(scenario)
    epic.stories.append(story)
    story_map.epics.append(epic)
    return story_map


with description("a walk of an explorer listing a scenario of the same name as one the story map holds, but another node") as self:
    with before.all:
        self.folder = SPEC_FOLDERS.temporary()
        version = CanvasVersions(Path(self.folder.name) / "design-canvas").start_next()
        screen = Screen("Cart", 1)
        screen.prototype = "cart.dc.html"
        listed = _cart_map("Choose Lines")
        screen.show_story(listed.epics[0].stories[0])
        ux_map = UxMap.create()
        ux_map.append_screen(screen)
        for name, text in GraphCanvas.of(listed, ux_map).files().items():
            (version.folder / name).parent.mkdir(parents=True, exist_ok=True)
            (version.folder / name).write_text(text, encoding="utf-8")
        walked = GraphCanvas.of(_cart_map("Review Lines")).canvas()
        self.report = StoryCanvasWalk(version).walk(walked)

    with after.all:
        self.folder.cleanup()

    with it("should report the scenario as one the story map holds no node of, never matched by its name"):
        expect([(step.scenario, step.error) for step in self.report.steps]).to(
            equal([("View the cart", "the story map holds no node of this scenario")]))
