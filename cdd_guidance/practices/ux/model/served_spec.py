"""What a screen serves, in the one notation every text format lists it in, and the kind of navigation a transition is."""

import json

from expects import be_false, be_true, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.ux.model.nodes import Screen, Transition
from cdd_guidance.practices.ux.model.served import NavType

_BROWSE = "[Browse Books](#shop/browse-books)"
_CHECK_OUT = "[Check Out](#shop/check-out)"
_PAID = "[Cart › Pay › Then it is paid](#shop/cart/pay/step-1)"
_PAY = "[Cart › Pay](#shop/cart/pay)"

with description("what a screen serves"):
    with before.each:
        self.screen = Screen("Cart", 1)

    with context("read from a card's lines"):
        with before.each:
            self.screen.served.read_lines([f"Stories: {_BROWSE} · {_CHECK_OUT}", f"Scenarios: {_PAY}", "Domain terms: Cart"])

        with it("should serve each thing listed under each kind's heading"):
            expect((self.screen.story_keys, self.screen.scenario_keys)).to(equal(([_BROWSE, _CHECK_OUT], [_PAY])))

        with it("should write the same lines back, a line for each kind it serves any of"):
            expect(self.screen.served.as_lines(lambda link: link.written)).to(
                equal([f"Stories: {_BROWSE} · {_CHECK_OUT}", f"Scenarios: {_PAY}"]))

    # Card a9b751363a0e: a drawing or a board that still lists steps on their own reads, as ux.json does, so the rest of
    # the map reads and steps-reach-a-screen-through-pairs reports them.
    with context("read from an older card that lists steps on their own under Steps"):
        with before.each:
            self.screen.served.read_lines([f"Steps: {_PAID} · {_PAY}/step-2"])

        with it("should keep them as the step_keys field held alone, as ux.json names it"):
            expect(self.screen.steps_served_alone).to(equal({"step_keys": [_PAID, f"{_PAY}/step-2"]}))

        with it("should serve none of them"):
            expect(self.screen.story_keys + self.screen.scenario_keys).to(equal([]))

    with context("that holds fields of steps served alone, one of them a mapping"):
        with before.each:
            self.held = {"step_keys": [_PAID], "step_states": {_PAID: {"page": "paid"}, f"{_PAY}/step-2": {"page": "cart"}}}
            self.screen.steps_served_alone = dict(self.held)
            self.lines = self.screen.served.as_lines(lambda link: link.written)

        with it("should write each field as a line of its own, headed by its field and holding its value as JSON"):
            expect(self.lines).to(equal([f"step_keys: {json.dumps([_PAID], ensure_ascii=False)}",
                                         f"step_states: {json.dumps(self.held['step_states'], ensure_ascii=False)}"]))

        with it("should read the same fields back from those lines"):
            again = Screen("Cart", 1)
            again.served.read_lines(self.lines)
            expect(again.steps_served_alone).to(equal(self.held))

    # Card 24442dc53aa9: a link that names no path stopped the read of the whole map; it is kept for the rule to report.
    with context("read from a card that lists a scenario by its key alone"):
        with before.each:
            self.screen.served.read_lines([f"Scenarios: {_PAY} · Cart › Pay later"])

        with it("should keep the key alone as written, after the links it serves"):
            expect(self.screen.scenario_keys).to(equal([_PAY, "Cart › Pay later"]))

        with it("should write it back on the same line"):
            expect(self.screen.served.as_lines(lambda link: link.written)).to(equal([f"Scenarios: {_PAY} · Cart › Pay later"]))

        with it("should be copied with the links it serves"):
            copy = Screen("Cart", 1)
            copy.show_what(self.screen)
            expect(copy.scenario_keys).to(equal([_PAY, "Cart › Pay later"]))

    with context("served by a callout line's heading in any case"):
        with it("should name the kind the heading lists"):
            self.screen.served.serve(self.screen.served.kind_headed("scenarios"), _PAY)
            expect(self.screen.scenario_keys).to(equal([_PAY]))

with description("a transition's kind of navigation"):
    with it("should be an action when it is made"):
        expect(Transition("Open", 1).nav_type).to(equal("action"))

    with it("should save as the string it is written as"):
        transition = Transition("Open", 1)
        transition.nav_type = "top nav"
        expect((transition.nav_type, transition.nav_type.is_named_on_label)).to(equal(("top nav", True)))

    with it("should read a dashed line with no kind kept as a tab"):
        expect(NavType.from_drawn("", True).is_tab).to(be_true)

    with it("should name neither an action nor a tab on a drawing's label"):
        expect(NavType.ACTION.is_named_on_label or NavType.TAB.is_named_on_label).to(be_false)
