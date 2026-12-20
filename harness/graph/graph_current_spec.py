"""A graph is made current before it is read (CDR 0005 §3-§5), the one way: opened by names from its saved graph when
the save can be used, its candidate files, those holding each practice's names and those it has read, are hashed and
compared with the manifest of what it was read from, and only the files changed, added or removed are read again, in
one refresh whose save is put off. Any other file changed since is read when a node of it is opened. These examples run
a recording build, so they say what is read, never how."""

import json
import os
import shutil
from pathlib import Path

from expects import be_none, equal, expect
from mamba import after, before, context, description, it

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.graph import Graph
from harness.graph.graph_build import BuildStep, BuildTask
from harness.graph.graph_manifest import content_hash
from harness.graph.graph_rebuilt import GraphRebuilt
from harness.graph.saved_graph import SavedGraph
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# A working copy of eight classes, so one changed file is far less than a quarter of what the graph reads.
_CLASSES = [f"item_{number}" for number in range(8)]
# What a read that fails says.
_READ_FAILURE = "the class cannot be read"


class _BuildRun:
    """One step a recording build was asked to run: the step, whether it saves, the files the graph's scope named
    (none for the whole working copy), and the manifest the graph held, which a save writes beside it."""

    def __init__(self, graph: Graph, task: BuildTask, state: SavedGraph | None) -> None:
        folder = graph.scope.folder
        named = graph.scope.named
        self.step = task.step
        self.saves = task.saves
        self.checks = task.checks
        self.named = None if named is None else [path.relative_to(folder.resolve()).as_posix() for path in named]
        self.manifest = graph.manifest
        self.from_saved = state is not None


# What a recording build hands over from the graph's own build: what that build keeps, which the graph reads, and the
# settling of the heap after a restore, never a step it runs.
_KEPT_BY_THE_REAL_BUILD = frozenset({"links_owed", "heap_settled_unwalked"})


class _RecordingBuild:
    """A graph's build that records each step it is asked to run and reads nothing; told to, it fails the next one, as
    a read that meets a file it cannot read does."""

    def __init__(self, graph: Graph) -> None:
        self._graph = graph
        # What the graph's own build keeps besides its runs, such as the links it owes, the graph reads from it.
        self._real = graph.build
        self.runs: list[_BuildRun] = []
        # The files whose nodes the graph was asked to drop, reading nothing in their place, by their names.
        self.forgotten: list[list[str]] = []
        self.fails = False
        # The changes counted, each step run counted as one, as a real build changes what the graph holds.
        self.revision = 0

    def __getattr__(self, name: str):
        """What the graph's own build keeps that the graph reads, and nothing that builds: a call that would build
        through the real build is refused, so an example that says no build ran cannot pass while one does."""
        if name not in _KEPT_BY_THE_REAL_BUILD:
            raise AssertionError(f"the recording build was asked for {name}, which it does not record")
        return getattr(self._real, name)

    def changed(self) -> None:
        """What the graph holds changed; a recording build keeps no answer that could stop standing for it."""
        self.revision += 1

    def forget(self, files: list[Path]) -> None:
        """Note the files whose nodes the graph drops, as a graph opened again by names does with a file changed since
        that holds no part of the hierarchy, and drop nothing."""
        folder = self._graph.scope.folder.resolve()
        self.forgotten.append(sorted(Path(file).resolve().relative_to(folder).as_posix() for file in files))

    def facts_changed(self) -> None:
        """A node's facts changed, which a real build counts as a change too."""
        self.revision += 1

    def run(self, task: BuildTask, state: SavedGraph | None = None) -> None:
        self.revision += 1
        self.runs.append(_BuildRun(self._graph, task, state))
        if self.fails:
            raise ValueError(_READ_FAILURE)


# The folder each context of a description works in, removed once the description ends.
_MADE: list[Path] = []


def _working_copy() -> Path:
    folder = Path(SPEC_FOLDERS.made())
    _MADE.append(folder)
    (folder / "src").mkdir()
    for name in _CLASSES:
        _write(folder, f"src/{name}.py", f"class {name.title().replace('_', '')}:\n    pass\n")
    return folder


def _write(folder: Path, name: str, text: str) -> None:
    (folder / name).write_bytes(text.encode("utf-8"))


def _opened(folder: Path, practices: tuple[str, ...] = ("clean_engineering",)) -> tuple[Graph, _RecordingBuild]:
    """A graph of practices, Clean Engineering unless named, opened on folder the one way (``load_json``), from what is
    saved there when it can be used, then given a recording build."""
    graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key in practices])
    graph.load_json(folder)
    build = graph.build = _RecordingBuild(graph)
    return graph, build


# The practices a graph holding code and a story map reads.
_CODE_AND_STORIES = ("clean_engineering", "stories")


def _saved_by_names(folder: Path, practices: tuple[str, ...] = ("clean_engineering",)) -> None:
    """Open folder by names into a graph of practices, read every file a practice reads there, and save it with its
    manifest, as a cdd server leaves a session's graph between chats."""
    graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key in practices])
    graph.load_json(folder)
    graph.reads.open_files(sorted(path for path in folder.rglob("*") if path.is_file()))
    graph.save_json()


def _held_as_saved(folder: Path, practices: tuple[str, ...] = ("clean_engineering",)) -> tuple[Graph, _RecordingBuild]:
    """A graph of practices saved from folder with its manifest (``_saved_by_names``), then opened again from that file,
    as a restarted cdd server holds a session's graph, with a recording build."""
    _saved_by_names(folder, practices)
    return _opened(folder, practices)


def _saved_hash(folder: Path, name: str) -> str:
    """The content hash the file saved in folder keeps for the file called name, read from disk as it is, writing nothing first."""
    saved = SavedGraph.from_document(json.loads((folder / ".context" / "graph.json").read_text(encoding="utf-8")))
    return saved.manifest.file_key.state_of(name).content_hash


def _counting_saves(graph: Graph) -> list[int]:
    """A list holding how often graph writes its file from now on, counted as it writes."""
    count = [0]
    save = graph.save_json

    def counted():
        count[0] += 1
        return save()

    graph.save_json = counted
    return count


with description("a graph made current before it is read"):

    with after.all:
        for folder in _MADE:
            shutil.rmtree(folder, ignore_errors=True)
        _MADE.clear()

    with before.all:
        # The practices' code is loaded once, by a graph saved and opened again before any example, so no example's
        # time is spent loading it.
        warmed = _working_copy()
        (warmed / ".context").mkdir()
        _write(warmed, ".context/story-map.md", "# Sell Items\n\n## Sell Item\n")
        _held_as_saved(warmed, _CODE_AND_STORIES)
        shutil.rmtree(warmed, ignore_errors=True)


    with context("held as saved, with nothing changed since"):

        with before.all:
            self.folder = _working_copy()
            self.graph, self.build = _held_as_saved(self.folder)
            self.rebuilt = self.graph.current()

        with it("should answer that nothing was rebuilt"):
            expect(self.rebuilt).to(be_none)

        with it("should run no build"):
            expect(self.build.runs).to(equal([]))

    with context("held as saved, with one file changed since"):

        with before.all:
            self.folder = _working_copy()
            self.graph, self.build = _held_as_saved(self.folder)
            _write(self.folder, "src/item_3.py", "class Item3:\n    def sell(self) -> None:\n        return None\n")
            self.rebuilt = self.graph.current()

        with it("should answer that nothing was rebuilt"):
            expect(self.rebuilt).to(be_none)

        with it("should run one refresh naming exactly that file, putting off the save"):
            expect([(run.step, run.named, run.saves) for run in self.build.runs]).to(equal([(BuildStep.REFRESH, ["src/item_3.py"], False)]))

        with it("should save it with the manifest of the file as it is now"):
            state = self.build.runs[0].manifest.file_key.state_of("src/item_3.py")
            expect(state.content_hash).to(equal(content_hash(self.folder / "src" / "item_3.py")))

    with context("held as saved, made current once, then made current again with nothing changed since"):

        with before.all:
            self.folder = _working_copy()
            self.graph, self.build = _held_as_saved(self.folder)
            self.graph.current()
            self.manifest = self.graph.manifest
            self.rebuilt = self.graph.current()

        with it("should keep the manifest it held, looking at no file, since nothing under its folder was written"):
            expect(self.graph.manifest is self.manifest).to(equal(True))

        with it("should run no build"):
            expect(self.build.runs).to(equal([]))

    with context("held as saved, made current once, then made current again after one file was written"):

        with before.all:
            self.folder = _working_copy()
            self.graph, self.build = _held_as_saved(self.folder)
            self.graph.current()
            _write(self.folder, "src/item_5.py", "class Item5:\n    def sell(self) -> None:\n        return None\n")
            self.graph.current()

        with it("should run one refresh naming exactly that file"):
            expect([(run.step, run.named) for run in self.build.runs]).to(equal([(BuildStep.REFRESH, ["src/item_5.py"])]))

        with it("should keep that file in its manifest as it is now"):
            expect(self.graph.manifest.file_key.state_of("src/item_5.py").content_hash).to(equal(content_hash(self.folder / "src" / "item_5.py")))

        with context("then made current again after that file was removed"):

            with before.all:
                self.build.runs.clear()
                (self.folder / "src" / "item_5.py").unlink()
                self.graph.current()

            with it("should run one refresh naming the file removed, so its nodes go"):
                expect([(run.step, run.named) for run in self.build.runs]).to(equal([(BuildStep.REFRESH, ["src/item_5.py"])]))

            with it("should keep that file in its manifest no more"):
                expect(self.graph.manifest.file_key.state_of("src/item_5.py")).to(be_none)

    with context("held as saved, made current once, then made current again after its folder of code was renamed"):

        with before.all:
            self.folder = _working_copy()
            self.graph, self.build = _held_as_saved(self.folder)
            self.graph.current()
            os.replace(self.folder / "src", self.folder / "code")
            self.graph.current()

        with it("should read again the old folder and every file it kept under it, which are gone"):
            expect(sorted(name for run in self.build.runs for name in run.named or [])).to(equal(["src", *sorted(f"src/{name}.py" for name in _CLASSES)]))

    with context("held as saved with its story map in this process, with the story map changed since"):

        with before.all:
            self.folder = _working_copy()
            (self.folder / ".context").mkdir()
            _write(self.folder, ".context/story-map.md", "# Sell Items\n\n## Sell Item\n")
            self.graph, self.build = _held_as_saved(self.folder, _CODE_AND_STORIES)
            _write(self.folder, ".context/story-map.md", "# Sell Items\n\n## Sell Items\n")
            self.graph.load_json(self.folder, None, ["stories"])

        with it("should run no build for a view of the stories practice, since files are read on load or refresh"):
            expect(self.build.runs).to(equal([]))

    with context("held as saved with its story map, with code and the story map changed since"):

        with before.all:
            self.folder = _working_copy()
            (self.folder / ".context").mkdir()
            _write(self.folder, ".context/story-map.md", "# Sell Items\n\n## Sell Item\n")
            self.graph, self.build = _held_as_saved(self.folder, _CODE_AND_STORIES)
            _write(self.folder, "src/item_3.py", "class Item3:\n    def sell(self) -> None:\n        return None\n")
            _write(self.folder, ".context/story-map.md", "# Sell Items\n\n## Sell Items\n")

        with context("that a view of the stories practice makes current"):

            with before.all:
                self.rebuilt = self.graph.load_json(self.folder, None, ["stories"])

            with it("should answer that nothing was rebuilt"):
                expect(self.rebuilt).to(be_none)

            with it("should run no build, since the graph checked the files of the practice's names when it opened"):
                expect(self.build.runs).to(equal([]))

            with context("that the whole graph is made current next"):

                with before.all:
                    self.build.runs.clear()
                    self.graph.current()

                with it("should run one refresh naming the story map and the code changed since"):
                    expect([(run.step, run.named) for run in self.build.runs]).to(equal([(BuildStep.REFRESH, [".context/story-map.md", "src/item_3.py"])]))

                with it("should run no rules on what that refresh reads, which a validate runs"):
                    expect([run.checks for run in self.build.runs]).to(equal([False]))

    # The Story UI shows the map's epics and stories, so it checks only the files they are read from at that level; a
    # story's own files are checked when a view shows that story.
    with context("held as saved with its story map, with a story's own file added since"):

        with before.all:
            self.folder = _working_copy()
            (self.folder / ".context").mkdir()
            _write(self.folder, ".context/story-map.md", "# Sell Items\n\n## Sell Item\n")
            self.graph, self.build = _held_as_saved(self.folder, _CODE_AND_STORIES)
            (self.folder / "story_tests").mkdir()
            _write(self.folder, "story_tests/sell_item_story.test.md", "# Sell Item\n")

        with context("that a view showing the map's epics and stories makes current for the files they are read from"):

            with before.all:
                self.graph.load_json(self.folder, None, ["stories"], [self.folder / ".context" / "story-map.md"])

            with it("should run no build, since the story map is as the graph read it"):
                expect(self.build.runs).to(equal([]))

    with context("held as saved, with a story map added since, and the whole graph made current"):

        with before.all:
            self.folder = _working_copy()
            self.graph, self.build = _held_as_saved(self.folder, _CODE_AND_STORIES)
            _write(self.folder, ".context/story-map.md", "# Sell Items\n\n## Sell Item\n")
            self.graph.current()

        with it("should run one refresh naming the story map, which holds the practice's names"):
            expect([(run.step, run.named) for run in self.build.runs]).to(equal([(BuildStep.REFRESH, [".context/story-map.md"])]))

        with it("should keep the story map in its manifest as it is now"):
            state = self.graph.manifest.file_key.state_of(".context/story-map.md")
            expect(state.content_hash).to(equal(content_hash(self.folder / ".context" / "story-map.md")))

    # Seen on main, 2026-12-11 (card b9893a823107): after a restart a step.rename waited four minutes, while its load of
    # the story map checked every story file and the build read again the story tests changed and deleted elsewhere.
    with context("held as saved, with two story files changed since, and a chat's node load naming one of them"):

        with before.all:
            self.folder = _working_copy()
            (self.folder / ".context").mkdir()
            (self.folder / "story_tests").mkdir()
            _write(self.folder, ".context/story-map.md", "# Sell Items\n\n## Sell Item\n\n## Return Item\n")
            _write(self.folder, "story_tests/sell_item_story.test.md", "## Story: Sell Item\n")
            _write(self.folder, "story_tests/return_item_story.test.md", "## Story: Return Item\n")
            self.graph, self.build = _held_as_saved(self.folder, _CODE_AND_STORIES)
            self.named = self.folder / "story_tests" / "sell_item_story.test.md"
            _write(self.folder, "story_tests/sell_item_story.test.md", "## Story: Sell Item\n\n### Scenario: Sell one\n")
            _write(self.folder, "story_tests/return_item_story.test.md", "## Story: Return Item\n\n### Scenario: Return one\n")
            with CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(answers_a_chat=True))):
                self.graph.load_json(self.folder, None, ["stories"], [self.named])
                self.read_before_answer = [run.named for run in self.build.runs]

        # A file the graph read, changed by hand since, is not read again as the graph is made current: a node tool finds
        # its node as the graph holds it and takes the hand edit as it writes, and reads the file again only when it finds
        # no node at its path (card 556ebd3823f5).
        with it("should read neither changed file before it answers, the graph holding both as it read them"):
            expect(self.read_before_answer).to(equal([]))

        with context("then a chat's view of the stories practice"):

            with before.all:
                self.build.runs.clear()
                with CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(answers_a_chat=True))):
                    self.graph.load_json(self.folder, None, ["stories"], [self.named])

            with it("should run no build, the practice checked once"):
                expect(self.build.runs).to(equal([]))

    with context("held as saved, with two story files changed since, and a node load naming one of them for no chat"):

        with before.all:
            self.folder = _working_copy()
            (self.folder / ".context").mkdir()
            (self.folder / "story_tests").mkdir()
            _write(self.folder, ".context/story-map.md", "# Sell Items\n\n## Sell Item\n\n## Return Item\n")
            _write(self.folder, "story_tests/sell_item_story.test.md", "## Story: Sell Item\n")
            _write(self.folder, "story_tests/return_item_story.test.md", "## Story: Return Item\n")
            self.graph, self.build = _held_as_saved(self.folder, _CODE_AND_STORIES)
            _write(self.folder, "story_tests/sell_item_story.test.md", "## Story: Sell Item\n\n### Scenario: Sell one\n")
            _write(self.folder, "story_tests/return_item_story.test.md", "## Story: Return Item\n\n### Scenario: Return one\n")
            self.graph.load_json(self.folder, None, ["stories"], [self.folder / "story_tests" / "sell_item_story.test.md"])

        with it("should read neither changed file before it answers, as for a chat's call"):
            expect([run.named for run in self.build.runs]).to(equal([]))

    with context("held as saved, with one file added and another removed since"):

        with before.all:
            self.folder = _working_copy()
            self.graph, self.build = _held_as_saved(self.folder)
            _write(self.folder, "src/basket.py", "class Basket:\n    pass\n")
            (self.folder / "src" / "item_5.py").unlink()
            self.graph.current()

        with it("should run one refresh naming the file removed, so its nodes go, the file added read when a node of it is opened"):
            expect([run.named for run in self.build.runs]).to(equal([["src/item_5.py"]]))

    with context("held as saved, with a file written again with the same content since"):

        with before.all:
            self.folder = _working_copy()
            self.graph, self.build = _held_as_saved(self.folder)
            path = self.folder / "src" / "item_2.py"
            path.write_bytes(path.read_bytes())
            later = path.stat().st_mtime_ns + 5_000_000_000
            os.utime(path, ns=(later, later))
            self.graph.current()

        with it("should run no build"):
            expect(self.build.runs).to(equal([]))

    with context("held as saved, with a file an action wrote and refreshed, then written back as it was"):

        with before.all:
            self.folder = _working_copy()
            self.graph, self.build = _held_as_saved(self.folder)
            path = self.folder / "src" / "item_4.py"
            was = path.read_bytes()
            path.write_bytes(b"class Item4:\n    sold = True\n")
            self.graph.refresh([str(path)])
            path.write_bytes(was)
            self.build.runs.clear()
            self.graph.current()

        with it("should run one refresh naming that file, since the graph read it as the action wrote it"):
            expect([run.named for run in self.build.runs]).to(equal([["src/item_4.py"]]))

    with context("held as saved, then refreshed with a file read running no rule, as a view or a restart reads it"):

        with before.all:
            self.folder = _working_copy()
            self.graph, self.build = _held_as_saved(self.folder)
            _write(self.folder, "src/item_4.py", "class Item4:\n    sold = True\n")
            self.graph.reads.refresh([str(self.folder / "src" / "item_4.py")], checks=False)
            self.build.runs.clear()

        with context("that a validate refreshes again with the rules"):

            with before.all:
                self.graph.refresh([str(self.folder / "src" / "item_4.py")])

            with it("should read the file again and run the rules on it, which the read before did not"):
                expect([(run.named, run.checks) for run in self.build.runs]).to(equal([(["src/item_4.py"], True)]))

        with context("that a view refreshes again running no rule"):

            with before.all:
                self.build.runs.clear()
                self.graph.reads.refresh([str(self.folder / "src" / "item_4.py")], checks=False)

            with it("should run no build, since the graph holds the file as it is now"):
                expect(self.build.runs).to(equal([]))

    with context("held as saved, then refreshed with a file an action wrote"):

        with before.all:
            self.folder = _working_copy()
            self.graph, self.build = _held_as_saved(self.folder)
            self.saved_before = (self.folder / ".context" / "graph.json").stat().st_mtime_ns
            _write(self.folder, "src/item_4.py", "class Item4:\n    sold = True\n")
            self.graph.refresh([str(self.folder / "src" / "item_4.py")])

        with it("should refresh that file without saving the graph"):
            expect([(run.step, run.named, run.saves) for run in self.build.runs]).to(equal([(BuildStep.REFRESH, ["src/item_4.py"], False)]))

        with it("should leave the graph's file unwritten"):
            expect((self.folder / ".context" / "graph.json").stat().st_mtime_ns).to(equal(self.saved_before))

        with context("then refreshed again, and its file read in this process"):

            with before.all:
                self.saves = _counting_saves(self.graph)
                _write(self.folder, "src/item_4.py", "class Item4:\n    sold = False\n")
                self.graph.refresh([str(self.folder / "src" / "item_4.py")])
                self.saved = SavedGraph.from_file(self.folder / ".context" / "graph.json")

            with it("should write the graph once, before the file is read"):
                expect(self.saves).to(equal([1]))

            with it("should keep the file as the last refresh read it"):
                expect(self.saved.manifest.file_key.state_of("src/item_4.py").content_hash).to(equal(content_hash(self.folder / "src" / "item_4.py")))

        with context("then saved as a spec asks"):

            with before.all:
                self.graph.reads.saving.wait_until_saved()

            with it("should keep the file as the refresh read it"):
                expect(_saved_hash(self.folder, "src/item_4.py")).to(equal(content_hash(self.folder / "src" / "item_4.py")))

    with context("narrowed to the files being edited, then refreshed with one of them"):

        with before.all:
            self.folder = _working_copy()
            self.graph, self.build = _opened(self.folder)
            self.graph.load_files(str(self.folder), ["clean_engineering"], ["src/item_0.py"])
            self.build.runs.clear()
            self.graph.refresh([str(self.folder / "src" / "item_0.py")])

        with it("should not save the graph, which holds only part of the working copy"):
            expect([run.saves for run in self.build.runs]).to(equal([False]))

    with context("held as saved, then changed in place of reading again a file a call wrote"):

        with before.all:
            self.folder = _working_copy()
            self.graph, self.build = _held_as_saved(self.folder)
            self.written = self.folder / "src" / "item_7.py"
            _write(self.folder, "src/item_7.py", "class Item7:\n    moved = True\n")
            self.graph.reads.changed_in_place([self.written], lambda: True)
            self.graph.reads.saving.wait_until_saved()
            self.saved = SavedGraph.from_document(json.loads((self.folder / ".context" / "graph.json").read_text(encoding="utf-8")))

        with it("should save the graph, keeping the file as written, so a restarted server does not read it again"):
            expect(self.saved.manifest.file_key.state_of("src/item_7.py").content_hash).to(equal(content_hash(self.written)))

    with context("held as saved, then changed in place by a chat's call"):

        with before.all:
            self.folder = _working_copy()
            self.graph, self.build = _held_as_saved(self.folder)
            self.written = self.folder / "src" / "item_7.py"
            _write(self.folder, "src/item_7.py", "class Item7:\n    moved = True\n")
            with CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(answers_a_chat=True))):
                self.graph.reads.changed_in_place([self.written], lambda: True)
            self.graph.reads.saving.wait_until_saved()
            self.saved = SavedGraph.from_document(json.loads((self.folder / ".context" / "graph.json").read_text(encoding="utf-8")))

        with it("should save the graph after the call answers, keeping the file as written"):
            expect(self.saved.manifest.file_key.state_of("src/item_7.py").content_hash).to(equal(content_hash(self.written)))

    with context("held as saved, with more than a quarter of its files changed since"):

        with before.all:
            self.folder = _working_copy()
            self.graph, self.build = _held_as_saved(self.folder)
            for name in _CLASSES[:3]:
                _write(self.folder, f"src/{name}.py", "class Changed:\n    pass\n")
            self.rebuilt = self.graph.current()

        with it("should answer that nothing was rebuilt"):
            expect(self.rebuilt).to(be_none)

        with it("should run one refresh naming the files changed, putting off the save"):
            expect([(run.step, run.named, run.saves) for run in self.build.runs]).to(equal([(BuildStep.REFRESH, [f"src/{name}.py" for name in _CLASSES[:3]], False)]))

    with context("held as saved, whose refresh of a changed file failed"):

        with before.all:
            self.folder = _working_copy()
            self.graph, self.build = _held_as_saved(self.folder)
            _write(self.folder, "src/item_1.py", "class Item1:\n    count = 2\n")
            self.build.fails = True
            try:
                self.graph.current()
            except ValueError:
                pass
            self.build.fails = False
            self.build.runs.clear()
            self.rebuilt = self.graph.current()

        with it("should open the graph by names again, saying the last refresh failed"):
            expect(self.rebuilt).to(equal(GraphRebuilt.from_failure(ValueError(_READ_FAILURE))))

        with it("should hold it again as saved and run no build, the changed file read when a node of it is opened"):
            expect(self.build.runs).to(equal([]))

        with it("should drop the changed file's nodes, rather than hold them as saved"):
            expect(self.build.forgotten).to(equal([["src/item_1.py"]]))

    with context("opened on a folder whose graph was saved with its manifest, nothing changed since"):

        with before.all:
            self.folder = _working_copy()
            _saved_by_names(self.folder)
            self.graph, self.build = _opened(self.folder)
            self.rebuilt = self.graph.current()

        with it("should answer that nothing was rebuilt"):
            expect(self.rebuilt).to(be_none)

        with it("should run no build, serving what was saved"):
            expect(self.build.runs).to(equal([]))

    with context("opened on a folder whose graph was saved with its manifest, one file changed since"):

        with before.all:
            self.folder = _working_copy()
            _saved_by_names(self.folder)
            _write(self.folder, "src/item_6.py", "class Item6:\n    total = 0\n")
            self.graph, self.build = _opened(self.folder)
            self.graph.current()

        with it("should run no build, forgetting the file's nodes until a node of it is opened"):
            expect(self.build.runs).to(equal([]))

        with it("should keep the file out of its manifest, so it is read when opened"):
            expect(self.graph.reads.has_read(self.folder / "src" / "item_6.py")).to(equal(False))

    # A cdd server restarted onto other code, as a repin restarts it, holds the graph it saved as it is, with the rule
    # results saved in it: the code that made the graph has no bearing on it, so only a file changed on disk is read.
    with context("opened on a folder whose graph was saved by a cdd server before it was repinned onto other code"):

        with before.all:
            self.folder = _working_copy()
            _saved_by_names(self.folder)
            saved = self.folder / ".context" / "graph.json"
            document = json.loads(saved.read_text(encoding="utf-8"))
            document["manifest"]["graph"]["code"] = "the code before a repin"
            saved.write_text(json.dumps(document), encoding="utf-8")
            self.graph, self.build = _opened(self.folder)
            self.rebuilt = self.graph.current()

        with it("should answer that nothing was rebuilt"):
            expect(self.rebuilt).to(be_none)

        with it("should read no file and run no rule"):
            expect(self.build.runs).to(equal([]))

        with context("and one file changed since"):

            with before.all:
                # The graph saved before the repin, as the context above leaves it, then a file changed.
                _write(self.folder, "src/item_6.py", "class Item6:\n    total = 0\n")
                self.graph, self.build = _opened(self.folder)
                self.rebuilt = self.graph.current()

            with it("should read no file, the changed one read when a node of it is opened"):
                expect(self.build.runs).to(equal([]))

    with context("opened on a folder whose graph was saved with no manifest"):

        with before.all:
            self.folder = _working_copy()
            _saved_by_names(self.folder)
            saved = self.folder / ".context" / "graph.json"
            document = json.loads(saved.read_text(encoding="utf-8"))
            del document["manifest"]
            saved.write_text(json.dumps(document), encoding="utf-8")
            self.graph, self.build = _opened(self.folder)
            self.rebuilt = self.graph.current()

        with it("should open the graph by names, holding nothing of the save"):
            expect((self.rebuilt, self.graph.reads.opened_by_names, self.graph.node("clean_engineering:OoadClass:src/item_0.py:Item0"))).to(equal((None, True, None)))

    with context("opened on a folder whose graph was saved with its manifest, then narrowed to the files being edited"):

        with before.all:
            self.folder = _working_copy()
            _saved_by_names(self.folder)
            self.graph, self.build = _opened(self.folder)
            self.graph.load_files(str(self.folder), ["clean_engineering"], ["src/item_0.py"])
            self.build.runs.clear()
            self.rebuilt = self.graph.current()

        with it("should answer that nothing was rebuilt"):
            expect(self.rebuilt).to(be_none)

        with it("should hold the saved graph again as saved, with its rule results, and run no build"):
            expect(self.build.runs).to(equal([]))
