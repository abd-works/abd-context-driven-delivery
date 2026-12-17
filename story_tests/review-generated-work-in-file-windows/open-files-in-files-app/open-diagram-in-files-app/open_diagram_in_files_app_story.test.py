from __future__ import annotations

from expects import contain, equal, expect

from space.kanban.board_tools_examples import ProjectTools, session_file_of
from space.session.spec_support.outside_folder import OutsideFolder
from tools.drawio_viewer.drawio_viewer import DiagramRefused, DrawioFiles
from story_test import and_, given, scenario, story, then, when

# Epic: Open Files In Files App
# Orders: 0.12.0.5
# The Python tier proves what the session answers for a diagram's link through the cdd tool session.diagram_link on a
# throwaway project, and what the draw.io viewer's files (tools/drawio_viewer/drawio_viewer.py, DrawioFiles) answer
# for a diagram it is asked to open or save. Opening a diagram beside the file list, the viewer that does not start,
# another project's diagram and the Files route refusing a diagram outside the session's folders are the page's and
# the draw.io viewer's: open-diagram-in-files-app.story.ui_e2e_spec.py beside this file, and
# space/guidance_panel/app/server/files-routes.spec.ts.

DIAGRAM = ".context/story-map.drawio"
# Interaction: the link the example's diagram holds, which reads beside the diagram as a file beside the project.
OUTSIDE_LINK = "../../Windows/win.ini"
# The example's link to *.git/config* and to *notes/win.ini*, as the diagram in .context writes each beside it.
GIT_LINK = "../.git/config"
LINKED_NOTES = "../notes/win.ini"
# The rows of Refuse a diagram the draw.io viewer is asked for outside a session's folders or inside .git: the request,
# the diagram and the refusal.
REFUSED_REQUESTS = {
    "example-1": ("open", "C:/Users/Public/plan.drawio", "is in no folder a session works in"),
    "example-2": ("save", "C:/Users/Public/plan.drawio", "is in no folder a session works in"),
    "example-3": ("open", ".git/plan.drawio", "is inside a .git folder"),
    "example-4": ("save", ".git/plan.drawio", "is inside a .git folder"),
}
# A diagram the draw.io viewer is asked for, which a refused request leaves as it was.
PLAN = "<mxfile><diagram><mxGraphModel><root/></mxGraphModel></diagram></mxfile>"


def diagram_linking(link: str) -> str:
    """A diagram whose one cell holds link."""
    return f'<mxfile><diagram><mxGraphModel><root><UserObject link="{link}"/></root></mxGraphModel></diagram></mxfile>'


def asked(files: DrawioFiles, request: str, diagram: str) -> object:
    """What the draw.io viewer's files answer when a request opens or saves diagram, or the refusal."""
    try:
        return files.read(diagram) if request == "open" else files.write(diagram, PLAN.replace("<root/>", "<root><mxCell/></root>"))
    except DiagramRefused as refused:
        return refused


def linked(project: ProjectTools, link: str) -> object:
    """What session.diagram_link of the files session answers for link in the story map's diagram, or its refusal."""
    project.ticket("files")
    try:
        return project.call("session.diagram_link", session=session_file_of("files"), diagram=DIAGRAM, link=link)
    except Exception as refused:  # noqa: BLE001 - the step reads what the refusal says
        return refused


# Story: Open Diagram In Files App
# Actor: Person
# | Requested (the person, 2026-11-15): the app's browser pane opens no tab of its own from a page, so a diagram opened in a new tab took the Files app's place there. It opens beside the file list instead.
with story("Open Diagram In Files App"):
    with scenario("Refuse a diagram's link to a file outside the session's folders"):
        with given("*story-map.drawio* holds a link to *../../Windows/win.ini*, a file outside every folder the session works in"):
            self.project = ProjectTools()
            (self.project.root / ".context").mkdir()
            (self.project.root / DIAGRAM).write_text(f'<mxfile><diagram><mxGraphModel><root><UserObject link="{OUTSIDE_LINK}"/></root></mxGraphModel></diagram></mxfile>', encoding="utf-8")
        with when("the Person presses that link in the draw.io editor"):
            self.answer = linked(self.project, OUTSIDE_LINK)
        with then("the tab says the link names a file outside the session's roots"):
            expect(str(self.answer)).to(contain(f"{OUTSIDE_LINK} is outside the session's roots"))
        with and_("the Files app does not open, so nothing of that file is shown"):
            expect(isinstance(self.answer, Exception)).to(equal(True))
            self.project.close()
    with scenario("Refuse a diagram's link into a .git folder"):
        with given("*story-map.drawio* holds a link to *.git/config*, inside the .git folder of the repository the session works in"):
            self.project = ProjectTools()
            (self.project.root / ".context").mkdir()
            (self.project.root / ".git").mkdir(exist_ok=True)
            (self.project.root / ".git" / "config").write_text("[core]\n", encoding="utf-8")
            (self.project.root / DIAGRAM).write_text(diagram_linking(GIT_LINK), encoding="utf-8")
        with when("the Person presses that link in the draw.io editor"):
            self.answer = linked(self.project, GIT_LINK)
        with then("the tab says the link names a file inside a .git folder"):
            expect(str(self.answer)).to(contain(f"{GIT_LINK} is inside a .git folder"))
        with and_("the Files app does not open, so nothing of that file is shown"):
            expect(isinstance(self.answer, Exception)).to(equal(True))
            self.project.close()
    with scenario("Refuse a diagram's link through a folder link that leads outside the session's folders"):
        with given("the folder *notes*, in the folder the session works in, is a link to a folder outside every folder the session works in, which holds *win.ini*"):
            self.project = ProjectTools()
            (self.project.root / ".context").mkdir()
            self.outside = OutsideFolder()
            self.outside.link_from(self.project.root / "notes")
        with and_("*story-map.drawio* holds a link to *notes/win.ini*"):
            (self.project.root / DIAGRAM).write_text(diagram_linking(LINKED_NOTES), encoding="utf-8")
        with when("the Person presses that link in the draw.io editor"):
            self.answer = linked(self.project, LINKED_NOTES)
        with then("the tab says the link names a file outside the session's roots, judged where the folder link leads"):
            expect(str(self.answer)).to(contain(f"{LINKED_NOTES} is outside the session's roots"))
        with and_("the Files app does not open, so nothing of that file is shown"):
            expect(isinstance(self.answer, Exception)).to(equal(True))
            self.project.close()
            self.outside.close()
    with scenario("Refuse a diagram the draw.io viewer is asked for outside a session's folders or inside .git"):
        # examples: example-1, example-2, example-3, example-4
        # outline-examples: {"example-1": {"request": "open", "diagram": "C:/Users/Public/plan.drawio", "refusal": "is in no folder a session works in"}, "example-2": {"request": "save", "diagram": "C:/Users/Public/plan.drawio", "refusal": "is in no folder a session works in"}, "example-3": {"request": "open", "diagram": ".git/plan.drawio", "refusal": "is inside a .git folder"}, "example-4": {"request": "save", "diagram": ".git/plan.drawio", "refusal": "is inside a .git folder"}}
        with given("the draw.io viewer serves the project the session works in"):
            self.project = ProjectTools()
            self.project.ticket("files")
            self.files = DrawioFiles(self.project.root)
            self.outside = OutsideFolder()
            # The example's C:/Users/Public/plan.drawio: a diagram in a folder outside every one a session works in.
            self.placed = {"C:/Users/Public/plan.drawio": self.outside.folder / "plan.drawio", ".git/plan.drawio": self.project.root / ".git" / "plan.drawio"}
            for diagram in self.placed.values():
                diagram.parent.mkdir(exist_ok=True)
                diagram.write_text(PLAN, encoding="utf-8")
        with when("a request asks it to <request> *<diagram>*"):
            # Each row of the Examples table, as REFUSED_REQUESTS writes them.
            self.named = {row: str(self.placed[diagram]) if diagram.startswith("C:") else diagram for row, (_, diagram, _) in REFUSED_REQUESTS.items()}
            self.answers = {row: asked(self.files, request, self.named[row]) for row, (request, _, _) in REFUSED_REQUESTS.items()}
        with then("it is refused, saying *<diagram>* <refusal>"):
            for row, (_, _, refusal) in REFUSED_REQUESTS.items():
                expect(str(self.answers[row])).to(contain(f"{self.named[row]} {refusal}"))
        with and_("the diagram is neither read nor written"):
            expect([type(answer).__name__ for answer in self.answers.values()]).to(equal(["DiagramRefused"] * len(REFUSED_REQUESTS)))
            expect([diagram.read_text(encoding="utf-8") for diagram in self.placed.values()]).to(equal([PLAN, PLAN]))
            self.project.close()
            self.outside.close()
    with scenario("Open a diagram of a session that works in a sub-folder"):
        # The Python tier proves the session and the viewer read the same file from the project's top; that the page names
        # the project it is opened on, never the session's sub-folder, is files-page.spec.ts's (FilesLink).
        with given("the session works in the sub-folder *src* of the project the Files app is opened on, and the Files app lists *src/.context/story-map.drawio*"):
            self.project = ProjectTools()
            self.project.ticket("files", workpath="src")
            (self.project.root / "src" / ".context").mkdir(parents=True)
            (self.project.root / "src" / DIAGRAM).write_text(PLAN, encoding="utf-8")
        with when("the Person opens *src/.context/story-map.drawio*"):
            self.checked = self.project.call("session.read_file", session=session_file_of("files"), path=f"src/{DIAGRAM}")
            self.opened = DrawioFiles(self.project.root).read(f"src/{DIAGRAM}")
        with then("the draw.io editor shows *src/.context/story-map.drawio* from the project's top, the file the session checked, not a *src/src/.context/story-map.drawio* that is not there"):
            expect((self.opened[1], self.checked["text"])).to(equal((PLAN, PLAN)))
            expect((self.project.root / "src" / "src").exists()).to(equal(False))
        with then("the session is asked for the diagram in the project the Files app is opened on, never in *src* as if it were a project of its own"):
            expect(self.checked["path"]).to(equal(f"src/{DIAGRAM}"))
            self.project.close()
