"""The links to a class's card once the class is renamed: each, in any markdown document of the project, leads to the
card's heading as it now reads, with what the heading says after the class's name, and so does each link to the card of a
class that extends it. A link was rewritten only when its address was the class's name alone, so one to `## Crew (crew.py)`
or to `## Night : Crew` led to a heading that is gone (card e8ba6f4fecb3)."""

from expects import be_empty, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed

_CARDS = "work/.context/work-model.md"
_FILES = {
    "work/crew.py": "class Crew:\n    def run(self) -> None:\n        pass\n\n\nclass Night(Crew):\n    def go(self) -> None:\n        pass\n\n\nclass Use:\n    def use(self, crew: Crew, night: Night) -> None:\n        crew.run()\n        night.go()\n",
    _CARDS: "# work\n\n## Crew (crew.py)\n\n------\n----\n+ run(): None\n\n## Night : Crew\n\n------\n----\n+ go(): None\n\n## Use\n\n------\n----\n+ use(crew: [Crew](work-model.md#crew-crewpy), night: Night): None\n\t-> [Crew](#crew-crewpy).run()\n\t-> [Night](work-model.md#night--crew).go()\n",
    "yard/crew.py": "class Crew:\n    def wait(self) -> None:\n        pass\n",
    "yard/.context/yard-model.md": "# yard\n\n## Crew\n\n------\n----\n+ wait(): None\n",
    "desk/.context/desk-model.md": "# desk\n\n## Desk\n\n------\n+ crew: [Crew](../../work/.context/work-model.md#crew-crewpy)\n+ other: [Crew](../../yard/.context/yard-model.md#crew)\n+ third: Crew\n----\n",
    "README.md": "# Crew\n\nEach [crew](work/.context/work-model.md#crew-crewpy) and its [night crew](work/.context/work-model.md#night--crew); see [the top](#crew), [`Crew`](work/.context/work-model.md#crew-crewpy) and [the other](yard/.context/yard-model.md#crew).\n",
}


def _renamed(text: str) -> str:
    """text with the Crew of `work` called Gang, where a link, a heading or a card of `work` says it is that one."""
    said = {"#crew-crewpy": "#gang-crewpy", "#night--crew": "#night--gang", "## Crew (crew.py)": "## Gang (crew.py)", "Night : Crew": "Night : Gang", "[Crew](work-model": "[Gang](work-model", "[Crew](#": "[Gang](#", "[`Crew`](work": "[`Gang`](work", "[Crew](../../work": "[Gang](../../work"}
    for old, new in said.items():
        text = text.replace(old, new)
    return text


class _RenamedCrew:
    def __init__(self, file: str, is_read: bool = True) -> None:
        self.project = EditedProject(_FILES, is_read=is_read)
        self.left = self.project.call("ooad-class.rename", file=file, read_path="work/crew", name="Gang")["cards_left_alone"]
        self.documents = {name: text for name, text in self.project.texts.items() if name.endswith(".md")}


with description("the links that lead to the card of a class that is renamed"):
    with before.all:
        self.documents = {name: _renamed(text) for name, text in _FILES.items() if name.endswith(".md")}
        self.left = ["desk/.context/desk-model.md line 8: + third: Crew"]

    with after.all:
        projects_closed()

    with context("that is named by its code, or by its card"):
        with before.all:
            self.renamed = [_RenamedCrew(file) for file in ("work/crew.py", _CARDS)]
            self.differences = [each.project.differences for each in self.renamed]

        with it("should lead to its heading and to that of the class extending it as both now read"):
            expect([each.documents for each in self.renamed]).to(equal([self.documents] * 2))

        with it("should say which class a card's line means, so a line with no link alone is left and named"):
            expect([each.left for each in self.renamed]).to(equal([self.left] * 2))

        with it("should be held by the graph as a fresh read of the cards holds them"):
            expect([*self.differences[0], *self.differences[1]]).to(be_empty)

    with context("as the first call on a graph that has read only names"):
        with before.all:
            self.renamed = [_RenamedCrew(file, is_read=False) for file in ("work/crew.py", _CARDS)]

        with it("should lead to the same headings, and the same line be left and named"):
            expect([(each.documents, each.left) for each in self.renamed]).to(equal([(self.documents, self.left)] * 2))
