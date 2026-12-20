"""Toggle Formats in a real browser, on the master app served for real (filter_page_browser.FilterPageStack): the
scenarios walked by hand on 2026-12-19
(.sessions/graph-fixes/walks/interact-with-generated-content-using-guidance-panel/toggle-formats/verdicts.md), step for
step with the walk's checks.

Each example opens the guidance page on checkout-flow, which works on Stories in Discovery, and makes the File Explorer
the parent the other panes follow, as the walk did, since only then can two formats be chosen together. A chip's state
is read from its title (Off, On, Master, Master at a stage) and the session's guidance version from its session.json. A
press another chat makes is posted to the same session's formats.enable, as the chat's formats.enable reaches it, from
the page at the same moment the Person presses a chip. The two scenarios of the change log have no screen: the
story test beside this file holds them.

Scenarios: toggle_formats_story.test.md beside this file."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect
from mamba import _it, after, before, context, description, it
from filter_page_browser import CHECKOUT_FLOW, FilterPageStack, choose_format, choose_stages, format_said, lead_with_files, settled

# The press another chat makes, posted from the page to the session's formats.enable at once with the Person's click,
# and the answer the page's own press brought: the call's status and the words it answered.
PRESSED_WITH_ANOTHER = """async ([url, label, other]) => {
    const chip = document.querySelector(`.format-toggle[title^="${label}:"]`);
    const sent = fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name: other, is_enabled: true }) });
    chip.click();
    const answer = await sent;
    return answer.status;
}"""
POSTED = """async ([url, name]) => {
    const answer = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name, is_enabled: true }) });
    return [answer.status, await answer.text()];
}"""
# The session's guidance selection, as the page reads it.
SELECTION = """async (url) => (await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' })).json()"""


def _session_named(stack: FilterPageStack) -> str:
    """checkout-flow as a route names it, by its session.json."""
    import urllib.parse

    return urllib.parse.quote((stack.project / ".sessions" / CHECKOUT_FLOW / "session.json").as_posix(), safe="")


def toggle_url(stack: FilterPageStack) -> str:
    """Where the page posts a press of checkout-flow's chips (Formats.enable)."""
    return f"/api/formats/{_session_named(stack)}/enable"


def selection_url(stack: FilterPageStack) -> str:
    """Where the page reads checkout-flow's guidance selection."""
    return f"/api/session/{_session_named(stack)}/guidance-selection"


def formats(page, *labels: str) -> dict[str, str]:
    return {label: format_said(page, label) for label in labels}


def press_chip(stack: FilterPageStack, page, label: str) -> dict:
    """Presses the chip label as the Person does and, once the session's formats answered it, the selection as it now
    stands, with the commands the play button runs."""
    with page.expect_response(lambda answer: "/formats/" in answer.url and answer.url.endswith("/enable")):
        page.locator(f'.format-toggle[title^="{label}:"]').click()
    return page.evaluate(SELECTION, selection_url(stack))


def opened_with_files_leading(stack: FilterPageStack):
    page = stack.open()
    lead_with_files(page)
    return page


with description("Story: Toggle Formats") as self:
    with context("Scenario: Keep two format presses made at the same moment"):
        with before.all:
            self.stack = FilterPageStack()
            self.page = opened_with_files_leading(self.stack)
            # Given checkout-flow's session works on Stories in Discovery, with the markdown chip chosen and the diagram chip not
            choose_format(self.page, "diagram", False)
            choose_format(self.page, "markdown", True)
            self.given = formats(self.page, "diagram", "markdown")
            self.version = self.stack.session_record["guidance"]["version"]
            # When the Person presses the markdown chip while another chat presses the diagram chip on the same session
            self.other_status = self.page.evaluate(PRESSED_WITH_ANOTHER, [toggle_url(self.stack), "markdown", "diagram"])
            self.shown = settled(lambda: formats(self.page, "diagram", "markdown"), lambda now: now["markdown"] == "Off" and now["diagram"] != "Off")

        with after.all:
            if getattr(self, "stack", None) is not None:
                self.stack.close()

        with it("Then checkout-flow's format chips show diagram chosen and markdown not"):
            expect((self.given, self.other_status, self.shown["markdown"], self.shown["diagram"] != "Off")).to(equal(({"diagram": "Off", "markdown": "Master"}, 200, "Off", True)))

        with it("And the guidance selection's version is raised once for each press"):
            record = settled(lambda: self.stack.session_record["guidance"], lambda guidance: guidance["version"] >= self.version + 2)
            expect((record["version"] - self.version, record["chips"]["diagram"], record["chips"]["markdown"])).to(equal((2, True, False)))

    with context("Scenario: Refuse a format press no chip stands for"):
        with before.all:
            self.stack = FilterPageStack()
            self.page = self.stack.open()
            # Given checkout-flow's session works on Stories in Discovery, whose chips are diagram and markdown
            self.chips = settled(lambda: self.page.locator(".format-toggle").evaluate_all("chips => chips.map(chip => chip.title.split(':')[0])"), lambda labels: "markdown" in labels)
            self.before = (self.stack.session_record["guidance"], formats(self.page, *self.chips))
            # When Claude Code presses the format drawio on checkout-flow's guidance selection
            self.status, self.said = self.page.evaluate(POSTED, [toggle_url(self.stack), "drawio"])

        with after.all:
            if getattr(self, "stack", None) is not None:
                self.stack.close()

        with it("Then the press is refused, naming drawio and the chips diagram and markdown"):
            expect((self.status != 200, [word for word in ("drawio", "diagram", "markdown") if word not in self.said])).to(equal((True, [])))

        with it("But checkout-flow's guidance selection and its version are not changed"):
            expect((self.stack.session_record["guidance"], formats(self.page, *self.chips))).to(equal(self.before))

    with context("Scenario: Turn off a format chip that holds a fidelity's only format"):
        with before.all:
            self.stack = FilterPageStack()
            self.page = self.stack.open()
            # Given checkout-flow's session works on Stories in Discovery, with markdown the only format chosen for the story map
            choose_format(self.page, "diagram", False)
            choose_format(self.page, "markdown", True)
            # When the Person presses the markdown chip off
            self.off = press_chip(self.stack, self.page, "markdown")
            self.shown_off = settled(lambda: format_said(self.page, "markdown"), lambda said: said == "Off")
            self.story_map = self.stack.session_record["practices"]["stories"]["fidelities"]["story_map"]["formats"]

        with after.all:
            if getattr(self, "stack", None) is not None:
                self.stack.close()

        with it("Then the markdown chip shows not chosen, the story map keeps markdown chosen, and the generate command the play button runs names no markdown"):
            expect((self.shown_off, self.story_map, "markdown" in self.off["commands"]["generate"])).to(equal(("Off", ["markdown"], False)))

        with it("And pressing the markdown chip again shows it chosen, and the generate command names markdown again"):
            on = press_chip(self.stack, self.page, "markdown")
            shown_on = settled(lambda: format_said(self.page, "markdown"), lambda said: said != "Off")
            expect((shown_on != "Off", "format=markdown" in on["commands"]["generate"])).to(equal((True, True)))

    with context("Scenario: Make one chosen format the master"):
        with before.all:
            self.stack = FilterPageStack()
            self.page = opened_with_files_leading(self.stack)
            # Given the diagram and markdown chips chosen and the diagram the master, Discovery's own
            choose_format(self.page, "markdown", True)
            for _ in range(3):
                if format_said(self.page, "diagram") == "Master":
                    break
                said = format_said(self.page, "diagram")
                self.page.locator('.format-toggle[title^="diagram:"]').click()
                settled(lambda: format_said(self.page, "diagram"), lambda now: now != said)
            self.given = formats(self.page, "diagram", "markdown")
            # When the Person presses the markdown chip on the guidance panel
            self.page.locator('.format-toggle[title^="markdown:"]').click()

        with after.all:
            if getattr(self, "stack", None) is not None:
                self.stack.close()

        with it("Then the markdown chip shows Master and the diagram chip shows On"):
            shown = settled(lambda: formats(self.page, "diagram", "markdown"), lambda now: now["markdown"] == "Master")
            expect((self.given, shown)).to(equal(({"diagram": "Master", "markdown": "On"}, {"diagram": "On", "markdown": "Master"})))

    with context("Scenario: Set off the master that a chosen stage does not offer"):
        with before.all:
            self.stack = FilterPageStack()
            self.page = opened_with_files_leading(self.stack)
            # Given Discovery and Implementation, with the markdown and code chips chosen and code made the master
            choose_stages(self.page, "Discovery", "Implementation")
            choose_format(self.page, "diagram", False)
            choose_format(self.page, "markdown", True)
            for _ in range(4):
                if format_said(self.page, "code") == "Master":
                    break
                said = format_said(self.page, "code")
                self.page.locator('.format-toggle[title^="code:"]').click()
                settled(lambda: format_said(self.page, "code"), lambda now: now != said)
            # And the code chip shows Master
            self.given = format_said(self.page, "code")
            # When the Person presses the code chip on the guidance panel
            self.page.locator('.format-toggle[title^="code:"]').click()

        with after.all:
            if getattr(self, "stack", None) is not None:
                self.stack.close()

        with it("Then the code chip shows Off"):
            shown = settled(lambda: format_said(self.page, "code"), lambda now: now == "Off")
            expect((self.given, shown)).to(equal(("Master", "Off")))

    with context("Scenario: Start a format chosen by its chip where the change log stands"):
        with _it("Then the scenarios' Python starts where the change log stands (no screen: the story test beside this file proves it)"):
            pass

    with context("Scenario: Pass the edits another fidelity wrote in the same story test"):
        with _it("Then the scenarios' Python passes the removal and the addition (no screen: the story test beside this file proves it)"):
            pass
