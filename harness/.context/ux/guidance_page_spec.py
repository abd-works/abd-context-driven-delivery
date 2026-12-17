"""The guidance page prototype's scripted states (GuidancePage.dc.html): each act its editor offers changes the page,
and the step groups a canvas screen hands it are drawn over the scenario's Givens. The page's script runs in node, once
for every page this spec asks for."""

import json
import re
import subprocess
from pathlib import Path

from expects import be_empty, equal, expect, have_length
from mamba import after, before, description, it

import cdd_guidance.practices  # noqa: F401  (registers the practices with PRACTICE_CATALOGUE)
from cdd_guidance.practices.ux.model.claude_design.step_paths import StepPaths
from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap
from space.session.spec_support.spec_folders import SPEC_FOLDERS

PAGE = Path(__file__).parent / "GuidancePage.dc.html"
RESTRICT = "interact-with-generated-content-using-guidance-panel/work-in-a-session/restrict-actions-to-active-session/"
LOCK = RESTRICT + "lock-tickets-that-are-not-the-active-session"
# the panes an outline's example row lays out, as the canvas hands them to the page
ROW_LAYOUT = {"panes on, left to right, with their share of the row": "Story UI 0.5, Content Viewer 0.5"}
# A scenario whose Givens lay out no panes, of a story the page opens with the Board and the File Explorer on, and an act
# of one of its steps; the one guidance page screen hands it no opening state of its own ('none')
CHOOSE_WORKPATH = "interact-with-generated-content-using-guidance-panel/work-in-a-session/choose-session-workpath-and-areas/choose-the-session-s-workpath"
HEAL = "interact-with-generated-content-using-guidance-panel/show-and-fix-errors/heal-errors-with-healing-instructions/"
HEALTH = "move-work-forward/move-work-forward-from-chat-bar/check-cdd-server-health-in-chat-bar/check-cdd-server-and-apps-in-chat-bar/"
RIGHT_PANEL = "interact-with-generated-content-using-guidance-panel/manage-comments-and-reviews/accept-reviews-and-decide-in-right-panel/"
# The acts that change what their scenario's Givens set up, such as a failure the chat bar holds or the pane an outline's
# row names, each with that scenario and row: over the plain page there is nothing for them to change.
ON_ITS_GIVENS = {
    "close-failure-dashboard": (HEALTH + "open-failure-from-its-icon/close-the-failure-dashboard-from-its-icon", {}),
    "status-row-shows-failures": (HEALTH + "show-failure-icon-in-status-row/show-a-failure-nobody-sent-to-be-fixed-as-a-red-icon", {}),
    "mc-close-right": (RIGHT_PANEL + "open-reports-in-one-right-panel/give-the-right-panel-s-width-back-when-it-is-closed", {}),
    "he-one-1": (HEAL + "heal-one-error-with-the-common-instructions-and-those-of-its-type", {}),
    "he-every-1": (HEAL + "heal-every-error-at-once", {}),
    "he-replace-1": (HEAL + "heal-an-error-whose-type-s-instructions-replace-the-common-ones", {}),
    "tf-every-pane-1": ("interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/toggle-fidelities/"
                        "every-open-pane-shows-only-the-stages-and-fidelities-chosen",
                        {"pane": "File Explorer", "what it shows": "the story map's files", "what it hides": "the scenario files"}),
}

# The page's script as a node module: the logic class the design canvas gives it, then the script, then its component
DRIVER = """
const Component = require('./page.js');
const asked = JSON.parse(require('fs').readFileSync(0, 'utf8'));
process.stdout.write(JSON.stringify(asked === 'acts' ? Component.scripted : asked === 'givens' ? Component.givenScenarios : asked.map(props => {
  const page = new Component(props);
  page.componentDidMount();
  return page.state;
})));
"""


# every act the page scripts: its When effects, the acts whose steps it keys actions by and its screens' own states; and every scenario whose
# Givens it sets up, by the scenario's path
SCRIPTED = ("\nComponent.scripted = Object.keys(ACTS).concat(Object.keys(STEP_PATHS), Object.keys(OPENS));"
            "\nComponent.givenScenarios = Object.keys(GIVEN_ACTIONS).concat(Object.keys(GIVENS));\nmodule.exports = Component;\n")
UX_MAP = Path(__file__).parent / "ux.json"
# A link of the UX map to a scenario or one of its steps: the scenario's path, the step's place after it left out.
_SCENARIO_LINK = re.compile(r"\]\(#([^)#]+?)(?:/step-[^)]*)?\)")


def _script(text: str) -> str:
    start = text.index(">", text.rindex("<script type=\"text/x-dc\" data-dc-script")) + 1
    return text[start:text.index("</script>", start)]


def _linked_scenarios(ux_map: Path) -> set:
    """The path of each scenario the UX map's screens link, by itself or by one of its steps: links the node tools keep
    on the scenario's path when a story or scenario is renamed or moved."""
    return set(_SCENARIO_LINK.findall(ux_map.read_text(encoding="utf-8")))


def _step_paths() -> StepPaths:
    """The paths of the Whens each act of the UX map's interactions carries out, as the render writes them."""
    return StepPaths.from_map(JsonUxMap.create().parse(UX_MAP.read_text(encoding="utf-8")))


def _paths_line(text: str) -> str:
    """The line of the page's script that holds the paths of the steps its acts carry out; empty when it holds none."""
    found = re.search(r"^const STEP_PATHS = .*;$", text, re.M)
    return found.group(0) if found else ""


def _act_options(text: str) -> list:
    return json.loads(re.search(r"data-props='([^']*)'", text).group(1))["act"]["options"]


class PageRuns:
    """The page's script in a folder of its own, drawing each page asked for in one node run."""

    def __init__(self, page: Path):
        self.text = page.read_text(encoding="utf-8")
        self.folder = Path(SPEC_FOLDERS.made(prefix="guidance-page-"))
        logic = "class DCLogic { constructor(props) { this.props = props || {}; } setState(next) { this.state = Object.assign({}, this.state, next); } }\n"
        (self.folder / "page.js").write_text(logic + _script(self.text) + SCRIPTED, encoding="utf-8")
        (self.folder / "drive.js").write_text(DRIVER, encoding="utf-8")

    def drawn(self, asked: list) -> list:
        done = subprocess.run(["node", "drive.js"], cwd=self.folder, input=json.dumps(asked), capture_output=True,
                              text=True, encoding="utf-8", check=True)
        return json.loads(done.stdout)


def _on(state: dict) -> list:
    return [pane["kind"] for pane in state["panes"] if pane.get("on")]


def _told(state: dict) -> list:
    return [pane["kind"] for pane in state["panes"] if pane.get("told")]


with description("the guidance page prototype's scripted states") as self:
    with before.all:
        self.runs = PageRuns(PAGE)
        self.options = sorted(set(_act_options(self.runs.text)) | set(self.runs.drawn("acts")))
        givens = [ON_ITS_GIVENS.get(act, ("", {})) for act in self.options]
        asked = [{"scenario": scenario, "example": example} for scenario, example in givens]
        asked += [{"scenario": scenario, "states": [{"act": act}], "example": example} for act, (scenario, example) in zip(self.options, givens)]
        asked += [
            {"scenario": "", "states": [], "act": "cm-queue-1", "example": {}},
            {"scenario": LOCK, "states": [{"act": "sub-work-in-a-session"}], "example": {}},
            {"scenario": LOCK, "states": [], "example": {}},
            {"scenario": "", "paneLayout": ROW_LAYOUT, "states": [{"act": "sub-work-in-a-session"}], "example": {}},
            {"scenario": "", "paneLayout": ROW_LAYOUT, "states": [], "example": {}},
            {"scenario": "", "states": [], "act": "none", "example": {}},
            {"scenario": "", "states": [{"act": "none"}], "example": {}},
            {"scenario": CHOOSE_WORKPATH, "states": [], "act": "none", "example": {}},
            {"scenario": CHOOSE_WORKPATH, "states": [{"act": "ws-browse-src"}], "act": "ws-browse-src", "example": {}},
        ]
        asked.append({"scenario": "", "states": [], "example": {}})
        drawn = self.runs.drawn(asked)
        count = len(self.options)
        self.before_act = dict(zip(self.options, drawn[:count]))
        self.by_act = dict(zip(self.options, drawn[count:2 * count]))
        (self.empty_states_with_act, self.lock_with_screen_state, self.lock_givens, self.row_with_screen_state, self.row_givens,
         self.none_as_givens, self.none_as_when, self.story_opens_at_givens, self.story_opens_at_step, self.seed) = drawn[2 * count:]

    with after.all:
        for file in self.runs.folder.iterdir():
            file.unlink()
        self.runs.folder.rmdir()

    with it("should change the page for every act its editor offers and every act it scripts, each as a step group's state"):
        unchanged = [act for act, state in self.by_act.items() if state == self.before_act[act]]
        expect(unchanged).to(have_length(0))

    with it("should draw the act chosen in the editor when no step group is given"):
        expect(self.empty_states_with_act).to(equal(self.by_act["cm-queue-1"]))

    with it("should keep the panes a scenario's Givens lay out under the screen's own state"):
        expect(self.lock_with_screen_state["panes"]).to(equal(self.lock_givens["panes"]))

    with it("should keep the panes an example row lays out under the screen's own state"):
        expect(self.row_with_screen_state["panes"]).to(equal(self.row_givens["panes"]))

    with it("should tell no pane at the Givens when the screen's own state is none"):
        expect(_told(self.none_as_givens)).to(equal([]))

    with it("should tell every pane on once when the Person opens the page"):
        expect(_told(self.none_as_when)).to(equal([pane["kind"] for pane in self.seed["panes"] if pane["on"]]))

    with it("should open a scenario at its Givens with the panes its story opens the page with"):
        expect(_on(self.story_opens_at_givens)).to(equal(["board", "files"]))

    with it("should keep the panes its story opens the page with at a step after the Givens"):
        expect(_on(self.story_opens_at_step)).to(equal(["board", "files"]))

    with it("should set up the Givens only of scenarios the UX map's screens link, each by its scenario's path"):
        linked = _linked_scenarios(UX_MAP)
        expect([path for path in self.runs.drawn("givens") if path not in linked]).to(have_length(0))

    with it("should key each step's actions by the path of a When a screen of the UX map carries out"):
        expect([stale for stale in _step_paths().stale_in(self.runs.text) if stale.startswith("STEP_ACTIONS")]).to(be_empty)

    with it("should hold the paths of the steps its acts carry out as the UX map links them"):
        expect(_paths_line(_step_paths().written_into(self.runs.text))).to(equal(_paths_line(self.runs.text)))
