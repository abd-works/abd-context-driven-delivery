"""A graph is made current before it is read (CDR 0005 §3-§5): its candidate files are hashed and compared with the
manifest of what it was read from, and only the files changed, added or removed are read again, in one refresh that
saves the graph with the new manifest. When the manifest cannot be trusted, the whole graph is read again, and the
answer says why. These examples run a recording build, so they say what is read, never how."""

import json
import os
import shutil
import threading
import time
from pathlib import Path

from expects import be_below, be_none, equal, expect
from mamba import after, before, context, description, it

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.graph import Graph
from harness.graph.graph_build import BuildStep, BuildTask, GraphBuildFailed
from harness.graph.graph_manifest import content_hash
from harness.graph.graph_rebuilt import GraphRebuilt
from harness.graph.saved_graph import SavedGraph
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# A working copy of eight classes, so one changed file is far less than a quarter of what the graph reads.
_CLASSES = [f"item_{number}" for number in range(8)]
# What a worker that fails writes to its errors.
_WORKER_ERRORS = "Traceback (most recent call last):\nValueError: the class cannot be read\n"


class _BuildRun:
    """One step a recording build was asked to run: the step, whether it saves, the files the graph's scope named
    (none for the whole working copy), and the manifest the graph held, which a save writes beside it."""

    def __init__(self, graph: Graph, task: BuildTask, state: SavedGraph | None) -> None:
        folder = graph.scope.folder
        named = graph.scope.named
        self.step = task.step
        self.saves = task.saves
        self.checks = task.checks
        self.lets_reads_go = task.lets_reads_go
        self.named = None if named is None else [path.relative_to(folder.resolve()).as_posix() for path in named]
        self.manifest = graph.manifest
        self.from_saved = state is not None


class _RecordingBuild:
    """A graph's build that records each step it is asked to run and reads nothing; told to, it fails the next one, as
    a worker that exits with an error does."""

    def __init__(self, graph: Graph) -> None:
        self._graph = graph
        self.runs: list[_BuildRun] = []
        self.fails = False
        # The changes counted, each step run counted as one, as a real build changes what the graph holds.
        self.revision = 0
        # A recording build never builds in a worker, so a refresh beside it never reads in the server's turn.
        self.running_apart = False
        # Nor does a call ever wait for its worker.
        self.worker_waiters = frozenset()

    def changed(self) -> None:
        """What the graph holds changed; a recording build keeps no answer that could stop standing for it."""
        self.revision += 1

    def facts_changed(self) -> None:
        """A node's facts changed, which a real build counts as a change too."""
        self.revision += 1

    def changed_by(self, files: list[Path], since: int) -> None:
        """Nothing to note: this build keeps no worker's answer."""

    def saved_as(self, file: Path, stamp: tuple[int, int] | None, revision: int) -> None:
        """Nothing to note: this build sends no worker the graph's saved file."""

    def read_again_after_build(self) -> list[Path]:
        """None: this build lets no other call change the graph while it runs."""
        return []

    def run(self, task: BuildTask, state: SavedGraph | None = None) -> None:
        self.revision += 1
        self.runs.append(_BuildRun(self._graph, task, state))
        if self.fails:
            raise GraphBuildFailed(1, _WORKER_ERRORS)


def _working_copy() -> Path:
    folder = Path(SPEC_FOLDERS.made())
    (folder / "src").mkdir()
    for name in _CLASSES:
        _write(folder, f"src/{name}.py", f"class {name.title().replace('_', '')}:\n    pass\n")
    return folder


def _write(folder: Path, name: str, text: str) -> None:
    (folder / name).write_bytes(text.encode("utf-8"))


def _opened(folder: Path, practices: tuple[str, ...] = ("clean_engineering",)) -> tuple[Graph, _RecordingBuild]:
    """A graph of practices, Clean Engineering unless named, opened on folder, reading back what is saved there, with a
    recording build."""
    graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key in practices])
    graph.reads.open_saved(folder)
    build = graph.build = _RecordingBuild(graph)
    return graph, build


# The practices a graph holding code and a story map reads.
_CODE_AND_STORIES = ("clean_engineering", "stories")


def _read_whole(folder: Path, practices: tuple[str, ...] = ("clean_engineering",)) -> tuple[Graph, _RecordingBuild]:
    """A graph of practices opened on folder with nothing saved and made current once, so it holds the manifest of
    every file it read, its build's record cleared."""
    graph, build = _opened(folder, practices)
    graph.current()
    build.runs.clear()
    return graph, build


def _held_as_saved(folder: Path, practices: tuple[str, ...]) -> tuple[Graph, _RecordingBuild]:
    """A graph of practices read whole from folder and saved with its manifest, then opened again from that file, as a
    restarted cdd server holds a session's graph: each practice is checked against the files the first time a view of
    it asks, while a graph read whole in this process reads no file for a view."""
    graph, _ = _read_whole(folder, practices)
    graph.save_json()
    return _opened(folder, practices)


def _saved_read_whole(folder: Path) -> None:
    """Read folder whole into a graph and save it with its manifest, as a session's graph is left between chats."""
    graph, _ = _read_whole(folder)
    graph.save_json()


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

    with before.each:
        self.folder = _working_copy()

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("opened on a folder with nothing saved"):

        with before.each:
            self.graph, self.build = _opened(self.folder)
            self.rebuilt = self.graph.current()

        with it("should rebuild the whole graph, saying no graph is saved yet"):
            expect(self.rebuilt).to(equal(GraphRebuilt("no graph is saved yet")))

        with it("should read the whole working copy once and save it"):
            expect([(run.step, run.named, run.saves) for run in self.build.runs]).to(equal([(BuildStep.READ, None, True)]))

        with it("should save it with the manifest of every file it read, hashed before the read"):
            manifest = self.build.runs[0].manifest
            expect(manifest.file_key.paths).to(equal([f"src/{name}.py" for name in _CLASSES]))

    # A forced load read whole with no manifest, so the next current read the whole working copy again, 103 s on a
    # slice of this repository (card 972d1a5df1db).
    with context("read whole by a load asked to read the working copy again, with nothing changed since"):

        with before.each:
            self.graph, self.build = _opened(self.folder)
            self.graph.load_working_copy(str(self.folder), {"clean_engineering": "."}, force=True)
            self.build.runs.clear()
            self.rebuilt = self.graph.current()

        with it("should answer that nothing was rebuilt"):
            expect(self.rebuilt).to(be_none)

        with it("should run no build"):
            expect(self.build.runs).to(equal([]))

    with context("read whole by a load that found no graph saved, with nothing changed since"):

        with before.each:
            self.graph, self.build = _opened(self.folder)
            self.graph.load_working_copy(str(self.folder), {"clean_engineering": "."})
            self.build.runs.clear()
            self.rebuilt = self.graph.current()

        with it("should answer that nothing was rebuilt"):
            expect(self.rebuilt).to(be_none)

        with it("should run no build"):
            expect(self.build.runs).to(equal([]))

    with context("read whole, with nothing changed since"):

        with before.each:
            self.graph, self.build = _read_whole(self.folder)
            self.rebuilt = self.graph.current()

        with it("should answer that nothing was rebuilt"):
            expect(self.rebuilt).to(be_none)

        with it("should run no build"):
            expect(self.build.runs).to(equal([]))

    with context("read whole, with one file changed since"):

        with before.each:
            self.graph, self.build = _read_whole(self.folder)
            _write(self.folder, "src/item_3.py", "class Item3:\n    def sell(self) -> None:\n        return None\n")
            self.rebuilt = self.graph.current()

        with it("should answer that nothing was rebuilt"):
            expect(self.rebuilt).to(be_none)

        with it("should run one refresh naming exactly that file, putting off the save"):
            expect([(run.step, run.named, run.saves) for run in self.build.runs]).to(equal([(BuildStep.REFRESH, ["src/item_3.py"], False)]))

        with it("should save it with the manifest of the file as it is now"):
            state = self.build.runs[0].manifest.file_key.state_of("src/item_3.py")
            expect(state.content_hash).to(equal(content_hash(self.folder / "src" / "item_3.py")))

    with context("read whole with its story map in this process, with the story map changed since"):

        with before.each:
            (self.folder / ".context").mkdir()
            _write(self.folder, ".context/story-map.md", "# Sell Items\n\n## Sell Item\n")
            self.graph, self.build = _read_whole(self.folder, _CODE_AND_STORIES)
            _write(self.folder, ".context/story-map.md", "# Sell Items\n\n## Sell Items\n")
            self.graph.load_json(self.folder, None, ["stories"])

        with it("should run no build for a view of the stories practice, since files are read on load or refresh"):
            expect(self.build.runs).to(equal([]))

    with context("held as saved with its story map, with code and the story map changed since"):

        with before.each:
            (self.folder / ".context").mkdir()
            _write(self.folder, ".context/story-map.md", "# Sell Items\n\n## Sell Item\n")
            self.graph, self.build = _held_as_saved(self.folder, _CODE_AND_STORIES)
            _write(self.folder, "src/item_3.py", "class Item3:\n    def sell(self) -> None:\n        return None\n")
            _write(self.folder, ".context/story-map.md", "# Sell Items\n\n## Sell Items\n")

        with context("that a view of the stories practice makes current"):

            with before.each:
                self.rebuilt = self.graph.load_json(self.folder, None, ["stories"])

            with it("should answer that nothing was rebuilt"):
                expect(self.rebuilt).to(be_none)

            with it("should run one refresh naming only the story map, never the code"):
                expect([(run.step, run.named) for run in self.build.runs]).to(equal([(BuildStep.REFRESH, [".context/story-map.md"])]))

            with it("should run no rules on what that refresh reads"):
                expect([run.checks for run in self.build.runs]).to(equal([False]))

            with context("that the whole graph is made current next"):

                with before.each:
                    self.build.runs.clear()
                    self.graph.current()

                with it("should run one refresh naming the code left unread"):
                    expect([(run.step, run.named) for run in self.build.runs]).to(equal([(BuildStep.REFRESH, ["src/item_3.py"])]))

                with it("should run no rules on what that refresh reads, which a validate runs"):
                    expect([run.checks for run in self.build.runs]).to(equal([False]))

    # The Story UI shows the map's epics and stories, so it checks only the files they are read from at that level; a
    # story's own files are checked when a view shows that story.
    with context("read whole with its story map, with a story's own file added since"):

        with before.each:
            (self.folder / ".context").mkdir()
            _write(self.folder, ".context/story-map.md", "# Sell Items\n\n## Sell Item\n")
            self.graph, self.build = _read_whole(self.folder, _CODE_AND_STORIES)
            (self.folder / "story_tests").mkdir()
            _write(self.folder, "story_tests/sell_item_story.test.md", "# Sell Item\n")

        with context("that a view showing the map's epics and stories makes current for the files they are read from"):

            with before.each:
                self.graph.load_json(self.folder, None, ["stories"], [self.folder / ".context" / "story-map.md"])

            with it("should run no build, since the story map is as the graph read it"):
                expect(self.build.runs).to(equal([]))

    with context("held as saved, with a story map added since, which a view of the stories practice read"):

        with before.each:
            self.graph, self.build = _held_as_saved(self.folder, _CODE_AND_STORIES)
            _write(self.folder, ".context/story-map.md", "# Sell Items\n\n## Sell Item\n")
            self.graph.load_json(self.folder, None, ["stories"])

        with it("should keep the story map in its manifest as it is now"):
            state = self.graph.manifest.file_key.state_of(".context/story-map.md")
            expect(state.content_hash).to(equal(content_hash(self.folder / ".context" / "story-map.md")))

        with context("that the view makes current again after the graph changed elsewhere"):

            with before.each:
                self.build.changed()
                self.build.runs.clear()
                self.graph.load_json(self.folder, None, ["stories"])

            with it("should run no build, since the story map is read as it is"):
                expect(self.build.runs).to(equal([]))

        with context("that is removed, and the whole graph is made current"):

            with before.each:
                (self.folder / ".context" / "story-map.md").unlink()
                self.build.runs.clear()
                self.graph.current()

            with it("should run one refresh naming the story map, so its nodes go"):
                expect([(run.step, run.named) for run in self.build.runs]).to(equal([(BuildStep.REFRESH, [".context/story-map.md"])]))

            with it("should no longer keep the story map in its manifest"):
                expect(".context/story-map.md" in self.graph.manifest.file_key.paths).to(equal(False))

    # Seen on main, 2026-12-11 (card b9893a823107): after a restart a step.rename waited four minutes, while its load of
    # the story map checked every story file and a worker read again the story tests changed and deleted elsewhere.
    with context("held as saved, with two story files changed since, and a chat's node load naming one of them"):

        with before.each:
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
            self.graph.reads.put_off.wait_until_read()

        with it("should read the file it names before it answers"):
            expect("story_tests/sell_item_story.test.md" in self.read_before_answer[0]).to(equal(True))

        with it("should not read the other changed file before it answers"):
            expect(any("story_tests/return_item_story.test.md" in named for named in self.read_before_answer)).to(equal(False))

        with it("should read the other changed file after it answers, with no rules"):
            later = [(run.checks, "story_tests/return_item_story.test.md" in run.named) for run in self.build.runs[len(self.read_before_answer):]]
            expect(later).to(equal([(False, True)]))

        # Seen on main after the restart, 2026-12-11 (card 71a2fc920b2c): the read after the answer held the graph's
        # reads through its whole worker build, so the next chat's node load waited for it as before.
        with it("should let the graph's reads go while its worker reads the other changed file"):
            later = [run.lets_reads_go for run in self.build.runs[len(self.read_before_answer):]]
            expect(later).to(equal([True]))

        with context("then a chat's view of the stories practice"):

            with before.each:
                self.build.runs.clear()
                with CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(answers_a_chat=True))):
                    self.graph.load_json(self.folder, None, ["stories"], [self.named])

            with it("should run no build, the practice checked once"):
                expect(self.build.runs).to(equal([]))

    with context("held as saved, with two story files changed since, and a node load naming one of them for no chat"):

        with before.each:
            (self.folder / ".context").mkdir()
            (self.folder / "story_tests").mkdir()
            _write(self.folder, ".context/story-map.md", "# Sell Items\n\n## Sell Item\n\n## Return Item\n")
            _write(self.folder, "story_tests/sell_item_story.test.md", "## Story: Sell Item\n")
            _write(self.folder, "story_tests/return_item_story.test.md", "## Story: Return Item\n")
            self.graph, self.build = _held_as_saved(self.folder, _CODE_AND_STORIES)
            _write(self.folder, "story_tests/sell_item_story.test.md", "## Story: Sell Item\n\n### Scenario: Sell one\n")
            _write(self.folder, "story_tests/return_item_story.test.md", "## Story: Return Item\n\n### Scenario: Return one\n")
            self.graph.load_json(self.folder, None, ["stories"], [self.folder / "story_tests" / "sell_item_story.test.md"])

        with it("should read both changed files before it answers, as a spec's or a command's next read must find them read"):
            named = self.build.runs[0].named
            expect(["story_tests/sell_item_story.test.md" in named, "story_tests/return_item_story.test.md" in named]).to(equal([True, True]))

    with context("read whole, with one file added and another removed since"):

        with before.each:
            self.graph, self.build = _read_whole(self.folder)
            _write(self.folder, "src/basket.py", "class Basket:\n    pass\n")
            (self.folder / "src" / "item_5.py").unlink()
            self.graph.current()

        with it("should run one refresh naming both files"):
            expect([run.named for run in self.build.runs]).to(equal([["src/basket.py", "src/item_5.py"]]))

    with context("read whole, with a file written again with the same content since"):

        with before.each:
            self.graph, self.build = _read_whole(self.folder)
            path = self.folder / "src" / "item_2.py"
            path.write_bytes(path.read_bytes())
            later = path.stat().st_mtime_ns + 5_000_000_000
            os.utime(path, ns=(later, later))
            self.graph.current()

        with it("should run no build"):
            expect(self.build.runs).to(equal([]))

    with context("read whole, with a file an action wrote and refreshed, then written back as it was"):

        with before.each:
            self.graph, self.build = _read_whole(self.folder)
            path = self.folder / "src" / "item_4.py"
            was = path.read_bytes()
            path.write_bytes(b"class Item4:\n    sold = True\n")
            self.graph.refresh([str(path)])
            path.write_bytes(was)
            self.build.runs.clear()
            self.graph.current()

        with it("should run one refresh naming that file, since the graph read it as the action wrote it"):
            expect([run.named for run in self.build.runs]).to(equal([["src/item_4.py"]]))

    with context("read whole, then refreshed with a file read running no rule, as a view or a restart reads it"):

        with before.each:
            self.graph, self.build = _read_whole(self.folder)
            _write(self.folder, "src/item_4.py", "class Item4:\n    sold = True\n")
            self.graph.reads.refresh([str(self.folder / "src" / "item_4.py")], apart=False, checks=False)
            self.build.runs.clear()

        with context("that a validate refreshes again with the rules"):

            with before.each:
                self.graph.refresh([str(self.folder / "src" / "item_4.py")])

            with it("should read the file again and run the rules on it, which the read before did not"):
                expect([(run.named, run.checks) for run in self.build.runs]).to(equal([(["src/item_4.py"], True)]))

        with context("that a view refreshes again running no rule"):

            with before.each:
                self.graph.reads.refresh([str(self.folder / "src" / "item_4.py")], apart=False, checks=False)

            with it("should run no build, since the graph holds the file as it is now"):
                expect(self.build.runs).to(equal([]))

    with context("read whole, then refreshed with a file an action wrote"):

        with before.each:
            self.graph, self.build = _read_whole(self.folder)
            _write(self.folder, "src/item_4.py", "class Item4:\n    sold = True\n")
            self.graph.refresh([str(self.folder / "src" / "item_4.py")])

        with it("should refresh that file without saving the graph"):
            expect([(run.step, run.named, run.saves) for run in self.build.runs]).to(equal([(BuildStep.REFRESH, ["src/item_4.py"], False)]))

        with it("should leave the graph's file unwritten"):
            expect((self.folder / ".context" / "graph.json").is_file()).to(equal(False))

        with context("then refreshed again, and its file read in this process"):

            with before.each:
                self.saves = _counting_saves(self.graph)
                _write(self.folder, "src/item_4.py", "class Item4:\n    sold = False\n")
                self.graph.refresh([str(self.folder / "src" / "item_4.py")])
                self.saved = SavedGraph.from_file(self.folder / ".context" / "graph.json")

            with it("should write the graph once, before the file is read"):
                expect(self.saves).to(equal([1]))

            with it("should keep the file as the last refresh read it"):
                expect(self.saved.manifest.file_key.state_of("src/item_4.py").content_hash).to(equal(content_hash(self.folder / "src" / "item_4.py")))

        with context("then saved as a spec asks"):

            with before.each:
                self.graph.reads.saving.wait_until_saved()

            with it("should keep the file as the refresh read it"):
                expect(_saved_hash(self.folder, "src/item_4.py")).to(equal(content_hash(self.folder / "src" / "item_4.py")))

    with context("narrowed to the files being edited, then refreshed with one of them"):

        with before.each:
            self.graph, self.build = _opened(self.folder)
            self.graph.load_files(str(self.folder), ["clean_engineering"], ["src/item_0.py"])
            self.build.runs.clear()
            self.graph.refresh([str(self.folder / "src" / "item_0.py")])

        with it("should not save the graph, which holds only part of the working copy"):
            expect([run.saves for run in self.build.runs]).to(equal([False]))

    with context("read whole, then changed in place of reading again a file a call wrote"):

        with before.each:
            self.graph, self.build = _read_whole(self.folder)
            self.written = self.folder / "src" / "item_7.py"
            _write(self.folder, "src/item_7.py", "class Item7:\n    moved = True\n")
            self.graph.reads.changed_in_place([self.written], lambda: True, ["clean_engineering"])
            self.graph.reads.saving.wait_until_saved()
            self.saved = SavedGraph.from_document(json.loads((self.folder / ".context" / "graph.json").read_text(encoding="utf-8")))

        with it("should save the graph, keeping the file as written, so a restarted server does not read it again"):
            expect(self.saved.manifest.file_key.state_of("src/item_7.py").content_hash).to(equal(content_hash(self.written)))

    with context("read whole, then changed in place by a chat's call"):

        with before.each:
            self.graph, self.build = _read_whole(self.folder)
            self.written = self.folder / "src" / "item_7.py"
            _write(self.folder, "src/item_7.py", "class Item7:\n    moved = True\n")
            with CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(answers_a_chat=True))):
                self.graph.reads.changed_in_place([self.written], lambda: True, ["clean_engineering"])
            self.graph.reads.saving.wait_until_saved()
            self.saved = SavedGraph.from_document(json.loads((self.folder / ".context" / "graph.json").read_text(encoding="utf-8")))

        with it("should save the graph after the call answers, keeping the file as written"):
            expect(self.saved.manifest.file_key.state_of("src/item_7.py").content_hash).to(equal(content_hash(self.written)))

    with context("read whole, with more than a quarter of its files changed since"):

        with before.each:
            self.graph, self.build = _read_whole(self.folder)
            for name in _CLASSES[:3]:
                _write(self.folder, f"src/{name}.py", "class Changed:\n    pass\n")
            self.rebuilt = self.graph.current()

        with it("should rebuild the whole graph, saying how many files changed"):
            expect(self.rebuilt).to(equal(GraphRebuilt.from_changes(3, 8)))

        with it("should read the whole working copy once and save it"):
            expect([(run.step, run.named, run.saves) for run in self.build.runs]).to(equal([(BuildStep.READ, None, True)]))

    with context("read whole, whose refresh of a changed file failed"):

        with before.each:
            self.graph, self.build = _read_whole(self.folder)
            _write(self.folder, "src/item_1.py", "class Item1:\n    count = 2\n")
            self.build.fails = True
            try:
                self.graph.current()
            except GraphBuildFailed:
                pass
            self.build.fails = False
            self.build.runs.clear()
            self.rebuilt = self.graph.current()

        with it("should rebuild the whole graph, saying the last refresh failed"):
            expect(self.rebuilt).to(equal(GraphRebuilt.from_failure(GraphBuildFailed(1, _WORKER_ERRORS))))

        with it("should read the whole working copy once and save it"):
            expect([(run.step, run.named, run.saves) for run in self.build.runs]).to(equal([(BuildStep.READ, None, True)]))

    with context("opened on a folder whose graph was saved with its manifest, nothing changed since"):

        with before.each:
            _saved_read_whole(self.folder)
            self.graph, self.build = _opened(self.folder)
            self.rebuilt = self.graph.current()

        with it("should answer that nothing was rebuilt"):
            expect(self.rebuilt).to(be_none)

        with it("should run no build, serving what was saved"):
            expect(self.build.runs).to(equal([]))

    with context("opened on a folder whose graph was saved with its manifest, one file changed since"):

        with before.each:
            _saved_read_whole(self.folder)
            _write(self.folder, "src/item_6.py", "class Item6:\n    total = 0\n")
            self.graph, self.build = _opened(self.folder)
            self.graph.current()

        with it("should run one refresh naming exactly that file"):
            expect([(run.step, run.named) for run in self.build.runs]).to(equal([(BuildStep.REFRESH, ["src/item_6.py"])]))

    # A cdd server restarted onto other code, as a repin restarts it, holds the graph it saved as it is, with the rule
    # results saved in it: the code that made the graph has no bearing on it, so only a file changed on disk is read.
    with context("opened on a folder whose graph was saved by a cdd server before it was repinned onto other code"):

        with before.each:
            _saved_read_whole(self.folder)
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

            with before.each:
                _saved_read_whole(self.folder)
                saved = self.folder / ".context" / "graph.json"
                document = json.loads(saved.read_text(encoding="utf-8"))
                document["manifest"]["graph"]["code"] = "the code before a repin"
                saved.write_text(json.dumps(document), encoding="utf-8")
                _write(self.folder, "src/item_6.py", "class Item6:\n    total = 0\n")
                self.graph, self.build = _opened(self.folder)
                self.rebuilt = self.graph.current()

            with it("should read again only that file, putting off the save"):
                expect([(run.step, run.named, run.saves) for run in self.build.runs]).to(equal([(BuildStep.REFRESH, ["src/item_6.py"], False)]))

    with context("opened on a folder whose graph was saved with no manifest"):

        with before.each:
            _saved_read_whole(self.folder)
            saved = self.folder / ".context" / "graph.json"
            document = json.loads(saved.read_text(encoding="utf-8"))
            del document["manifest"]
            saved.write_text(json.dumps(document), encoding="utf-8")
            self.graph, self.build = _opened(self.folder)
            self.rebuilt = self.graph.current()

        with it("should rebuild the whole graph, saying the saved graph keeps no manifest"):
            expect(self.rebuilt).to(equal(GraphRebuilt("the saved graph keeps no manifest of the files it was made from")))

    with context("opened on a folder whose graph was saved with its manifest, then narrowed to the files being edited"):

        with before.each:
            _saved_read_whole(self.folder)
            self.graph, self.build = _opened(self.folder)
            self.graph.load_files(str(self.folder), ["clean_engineering"], ["src/item_0.py"])
            self.build.runs.clear()
            self.rebuilt = self.graph.current()

        with it("should answer that nothing was rebuilt"):
            expect(self.rebuilt).to(be_none)

        with it("should hold the saved graph again as saved, with its rule results, and run no build"):
            expect(self.build.runs).to(equal([]))


class _ChangingElsewhere:
    """Another call changing the graph, as a refresh in its worker does: it holds the graph's changing lock from a
    thread of its own until it is let go."""

    def __init__(self, graph: Graph) -> None:
        self._held = threading.Event()
        self._let_go = threading.Event()
        self._thread = threading.Thread(target=self._hold, args=(graph.reads.changing,), daemon=True)
        self._thread.start()
        self._held.wait()

    def _hold(self, changing) -> None:
        with changing:
            self._held.set()
            self._let_go.wait()

    def let_go(self) -> None:
        self._let_go.set()
        self._thread.join()


class _ReadingWholeElsewhere(_ChangingElsewhere):
    """Another call reading the whole working copy again, as one does after the code changed: it holds the graph's
    changing lock, and the practices it opened empty hold nothing, until it is let go."""

    def __init__(self, graph: Graph) -> None:
        self._reads = graph.reads
        super().__init__(graph)

    def _hold(self, changing) -> None:
        with changing:
            self._reads._reading_whole = True
            self._held.set()
            self._let_go.wait()
            self._reads._reading_whole = False


# Defect #121: a read that is no after-edit check, such as the story map giving its nodes identities, waited minutes on
# the graph's changing lock behind a refresh the after-edit checks had started.
with description("a graph read while another call is changing it"):

    with before.each:
        self.folder = _working_copy()

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("that holds the whole working copy, with one file changed since"):

        with before.each:
            self.graph, self.build = _read_whole(self.folder)
            _write(self.folder, "src/item_3.py", "class Item3:\n    def sell(self) -> None:\n        return None\n")
            changing = _ChangingElsewhere(self.graph)
            started = time.monotonic()
            self.rebuilt = self.graph.current()
            self.seconds = time.monotonic() - started
            changing.let_go()

        with it("should be read as last held at once, never waiting for the change"):
            expect(self.seconds).to(be_below(1.0))

        with it("should answer that nothing was rebuilt"):
            expect(self.rebuilt).to(be_none)

        with it("should run no build of its own"):
            expect(self.build.runs).to(equal([]))

        with context("that is read again once the change ends"):

            with before.each:
                self.graph.current()

            with it("should run one refresh naming the file changed since"):
                expect([(run.step, run.named) for run in self.build.runs]).to(equal([(BuildStep.REFRESH, ["src/item_3.py"])]))

    # A Story UI move made while the graph was read whole again, after the code changed, found no node of the story it
    # named: the read had opened the practices empty, and the move was answered from them.
    with context("that is being read whole again"):

        with before.each:
            self.graph, self.build = _read_whole(self.folder)
            changing = _ReadingWholeElsewhere(self.graph)
            reading = threading.Thread(target=self.graph.current, daemon=True)
            reading.start()
            reading.join(0.05)
            self.waited = reading.is_alive()
            changing.let_go()
            reading.join()

        with it("should wait for the read, since it has nothing whole to be read from"):
            expect(self.waited).to(equal(True))

    with context("that holds nothing read whole yet"):

        with before.each:
            self.graph, self.build = _opened(self.folder)
            changing = _ChangingElsewhere(self.graph)
            reading = threading.Thread(target=self.graph.current, daemon=True)
            reading.start()
            reading.join(0.05)
            self.waited = reading.is_alive()
            changing.let_go()
            reading.join()

        with it("should wait for the change, since it has nothing whole to be read from"):
            expect(self.waited).to(equal(True))

        with it("should read the whole working copy once the change ends"):
            expect([run.step for run in self.build.runs]).to(equal([BuildStep.READ]))
