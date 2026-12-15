"""A rename of a class or of a member that writes several files, when the system refuses one of them: every file is as it
was, the answer says so only when it is so, and the same call works once the file can be written. It left the files
written before the refused one with the new name and said nothing had changed (card e8ba6f4fecb3)."""

from expects import be_empty, contain, equal, expect, start_with
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed

_CARD, _USER_CARD = "work/.context/work-model.md", "use/.context/use-model.md"
_FILES = {
    "work/job.py": "class Job:\n    def run(self) -> None:\n        pass\n",
    "late/late.py": "from work.job import Job\n\n\nclass Late(Job):\n    def run(self) -> None:\n        super().run()\n",
    "use/first.py": "from work.job import Job\n\n\ndef first(job: Job) -> None:\n    job.run()\n",
    "use/second.py": "from work.job import Job\n\n\ndef second(job: Job) -> None:\n    job.run()\n",
    _CARD: "# work\n\n## Job\n\n------\n----\n+ run(): None\n",
    _USER_CARD: "# use\n\n## Desk\n\n------\n+ job: Job\n",
}
_CLASS = ("ooad-class.rename", {"read_path": "work/job", "name": "Task"}, {"Job": "Task"})
_MEMBER = ("ooad-class.rename_member", {"read_path": "work/job", "member": "work/job/run", "name": "go"}, {"run(": "go("})
# A project whose classes none override the member, so its rename is one change, answered before code is written.
_WITH_NO_OVERRIDE = {file: text for file, text in _FILES.items() if file != "late/late.py"}


class _Refused:
    """A rename, named by the file by, in a project where the system refuses the write of one file, then made again once
    it is written again."""

    def __init__(self, rename: tuple, by: str, refused: str) -> None:
        tool, arguments, names = rename
        project = EditedProject(_FILES)
        with project.refusing(refused):
            self.said = project.refusal(tool, file=by, **arguments)
        self.texts, self.logged, self.differences = project.texts, project.operations_logged, project.differences
        project.call(tool, file=by, **arguments)
        self.made_again = project.texts
        self.renamed = {file: _called(text, names) for file, text in _FILES.items()}


def _called(text: str, names: dict[str, str]) -> str:
    for old, new in names.items():
        text = text.replace(old, new)
    return text


# Each rename, by the file that names the class, and the file the system refuses: a caller of it, its own code, the code
# of the class that overrides the member, whose rename is a change of its own, and its card.
_REFUSED = [(rename, by, refused) for rename in (_CLASS, _MEMBER) for by, refused in (("work/job.py", "use/second.py"), ("work/job.py", "late/late.py"), (_CARD, _CARD), (_CARD, _USER_CARD if rename is _CLASS else "late/late.py"))]


with description("a rename that writes several files, one of which the system refuses"):
    with before.all:
        self.refused = {(tool, by, refused): _Refused((tool, arguments, names), by, refused) for (tool, arguments, names), by, refused in _REFUSED}

    with after.all:
        projects_closed()

    with it("should leave every file as it was"):
        expect({case: each.texts for case, each in self.refused.items()}).to(equal(dict.fromkeys(self.refused, _FILES)))

    with it("should leave the change log without it and the graph as the files are"):
        expect({case: (each.logged, each.differences) for case, each in self.refused.items()}).to(equal(dict.fromkeys(self.refused, ([], set()))))

    with it("should say that nothing changed"):
        expect([said for said in (each.said for each in self.refused.values()) if "EditNotSaved" not in said or "nothing changed" not in said]).to(be_empty)

    with it("should be made whole once the file can be written"):
        expect({case: each.made_again for case, each in self.refused.items()}).to(equal({case: each.renamed for case, each in self.refused.items()}))


with description("a rename that fails while another hand changes a file it wrote"):
    with before.all:
        project = EditedProject(_FILES)
        texts, written = project.graph.file_texts, project.root / "use/first.py"
        swapped_in = texts._swapped_in

        def changed_meanwhile(path, text, tried_once):
            if path.name == "second.py":
                written.write_text("# mine\n", encoding="utf-8", newline="\n")
            swapped_in(path, text, tried_once)

        texts._swapped_in = changed_meanwhile
        with project.refusing("use/second.py"):
            self.said = project.refusal(_CLASS[0], file="work/job.py", **_CLASS[1])
        self.texts = project.texts

    with after.all:
        projects_closed()

    with it("should keep the other hand's words and put every other file back"):
        expect(self.texts).to(equal({**_FILES, "use/first.py": "# mine\n"}))

    with it("should name that file and what it holds, and not say that nothing changed"):
        expect(self.said).to(start_with("EditPartlyTakenBack"))
        expect(self.said).to(contain("first.py holds what another hand wrote there since the edit wrote it"))
        expect(self.said).not_to(contain("nothing changed"))


with description("a rename that fails after an edit before it in a batch wrote one of its files"):
    with before.all:
        project = EditedProject(_FILES)
        added = {"tool": "ooad-class.new_member", "arguments": {"file": "work/job.py", "read_path": "work/job", "declaration": "late(): None"}}
        renamed = {"tool": _MEMBER[0], "arguments": {"file": "work/job.py", **_MEMBER[1]}}
        with project.refusing("use/second.py"):
            self.answered = project.call("graph.batch", edits=[added, renamed])
        self.texts, self.logged, self.differences = project.texts, project.operations_logged, project.differences

    with after.all:
        projects_closed()

    with it("should undo that edit alone"):
        expect(self.texts["work/job.py"]).to(equal("class Job:\n    def run(self) -> None:\n        pass\n\n    def late(self) -> None:\n        raise NotImplementedError\n"))
        expect((self.texts["use/first.py"], self.texts["late/late.py"])).to(equal((_FILES["use/first.py"], _FILES["late/late.py"])))

    with it("should keep the edit before it in the log, with no file waiting, and the graph as the files are"):
        expect((self.logged, self.answered["files_waiting"], self.differences)).to(equal((["new_member"], [], set())))


with description("a member renamed on its class's card, whose callers' code the system refuses"):
    with before.all:
        project = EditedProject(_WITH_NO_OVERRIDE)
        with project.refusing("use/second.py"):
            self.refused = project.refusal(_MEMBER[0], file=_CARD, **_MEMBER[1])
            self.texts, self.logged = project.texts, project.operations_logged
        project.call(_MEMBER[0], file=_CARD, **_MEMBER[1])
        self.written_after, self.differences = project.texts, project.differences

    with after.all:
        projects_closed()

    with it("should leave the card and the code as they were, and say that nothing changed"):
        expect((self.texts, self.logged)).to(equal((_WITH_NO_OVERRIDE, [])))
        expect(self.refused).to(contain("EditNotSaved", "nothing changed"))

    with it("should be made whole, its callers too, once the file can be written"):
        expect((self.written_after, self.differences)).to(equal(({file: _called(text, _MEMBER[2]) for file, text in _WITH_NO_OVERRIDE.items()}, set())))
