"""A small shop whose files another program holds open, or somebody changes, while its class is renamed: the project of the
examples of files that wait (files_waiting_spec.py) and of a change discarded (change_discarded_spec.py)."""

from pathlib import Path
from unittest.mock import patch

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject
from space.session.session_graph import SessionGraph

CARD, CALLER = "work/.context/work-model.md", "use/second.py"
FILES = {
    "work/job.py": "class Job:\n    def run(self) -> None:\n        pass\n",
    "use/first.py": "from work.job import Job\n\n\ndef first(job: Job) -> None:\n    job.run()\n",
    CALLER: "from work.job import Job\n\n\ndef second(job: Job) -> None:\n    job.run()\n",
    CARD: "# work\n\n## Job\n\n------\n----\n+ run(): None\n",
}
MINE = FILES[CALLER].replace("second", "mine")


def called(*names: tuple[str, str]) -> dict[str, str]:
    """The project's files with each of names, an old one and its new one, in place of the old."""
    files = dict(FILES)
    for old, new in names:
        files = {file: text.replace(old, new) for file, text in files.items()}
    return files


TASK = called(("Job", "Task"))
TASK_GO = called(("Job", "Task"), ("run(", "go("))


class Shop:
    """A project whose session's chat is told what its graph says."""

    def __init__(self, project: EditedProject | None = None) -> None:
        self.project = project or EditedProject(FILES)
        self.told: list[str] = []
        # What the chat is told with each of told, such as what to do and what was changed by hand.
        self.contexts: list[str] = []

    def renamed(self, name: str = "Task", path: str = "work/job", file: str = "work/job.py") -> dict:
        return self.called("ooad-class.rename", file=file, read_path=path, name=name)

    def member_renamed(self) -> dict:
        return self.called("ooad-class.rename_member", file="work/job.py", read_path="work/task", member="work/task/run", name="go")

    def member_renamed_on_main(self) -> dict:
        """The member renamed where the class still has its old name."""
        return self.called("ooad-class.rename_member", file="work/job.py", read_path="work/job", member="work/job/run", name="go")

    def called(self, tool: str, **arguments: object) -> dict:
        with self._telling():
            return self.project.call(tool, **arguments)

    def _telling(self) -> object:
        return patch.object(SessionGraph, "_told", lambda _, said, context, chat="": (self.told.append(said), self.contexts.append(context)))

    def next_server(self, root: Path | None = None) -> "Shop":
        """The project as the next server finds it, this one gone: its files and change log, in root."""
        shop = Shop(self.project.copied(root))
        with shop._telling():
            shop.project.operations_logged
        return shop

    def checked_out(self, branch: str, files: dict[str, str]) -> None:
        """Check branch out as git does, with files as it has them, which the graph then reads."""
        checked_out_in(self, branch)
        for file, text in files.items():
            (self.project.root / file).write_text(text, encoding="utf-8", newline="\n")
        self.project.graph.refresh([str(self.project.root / file) for file in files])

    def read_changed(self, *files: str) -> None:
        """Have the graph read files again, as a screen that shows them does."""
        with self._telling():
            self.project.graph.refresh([str(self.project.root / file) for file in files])

    def write(self, text: str) -> None:
        (self.project.root / CALLER).write_text(text, encoding="utf-8", newline="\n")

    @property
    def callers(self) -> list[str]:
        """The path of each operation the graph says calls one of the class, read from its code."""
        graph = self.project.graph
        self.project._session_graph.current_of("clean_engineering", [self.project.root / file for file in FILES])
        in_graph = next(each for each in graph.practices.opened.values() if each.key == "clean_engineering").reading.in_graph
        return sorted({f"{edge.parent.path} {edge.child.path}" for node in in_graph.nodes() if node.source is not None and node.source.file == CALLER for edge in in_graph.edge_index.leaving(node) if edge.kind == "invokes"})

    @property
    def lines_shown(self) -> str:
        """The first line the graph shows of the caller."""
        in_graph = next(each for each in self.project.graph.practices.opened.values() if each.key == "clean_engineering").reading.in_graph
        node = next(node for node in in_graph.nodes() if node.source is not None and node.source.file == CALLER and node.type.endswith("Operation"))
        node.source.forget_text()
        return node.source.text.splitlines()[0]


def checked_out_in(shop: Shop, branch: str) -> None:
    (shop.project.root / ".git" / "HEAD").write_text(f"ref: refs/heads/{branch}\n", encoding="utf-8")


def held_open(shop: Shop, *files: str) -> object:
    return shop.project.held_open(*files)


def refusing(shop: Shop, file: str) -> object:
    return shop.project.refusing(file)
