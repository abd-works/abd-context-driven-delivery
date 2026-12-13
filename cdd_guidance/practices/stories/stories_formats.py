"""Stories' formats: a render of Stories files draws the story map the session's knowledge graph holds of them. Story
tests in code, and scenarios files rendered to code, are drawn on their map, under every epic above their stories; a
thin slice drawn as a diagram is drawn as the increments the graph holds of the story map beside it."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from harness.graph.held_still import HeldStill
from harness.guidance.practice_formats import DrawnPart, PracticeFormats, Rendered, RenderRequest, Written
from harness.markdown.format import Format

from cdd_guidance.practices.stories.model.diagram_story_map import DiagramStoryMap
from cdd_guidance.practices.stories.model.drawn_map import DrawnMap
from cdd_guidance.practices.stories.model.graph_story_map import GraphStoryMap
from cdd_guidance.practices.stories.model.story_tree import StoryTree
from cdd_guidance.practices.stories.model.story_map_files import STORY_FILE_SUFFIXES, STORY_TESTS_FOLDER, THIN_SLICING_FILES, StoryMapFiles, is_story_map_file, preferred_maps
from cdd_guidance.practices.stories.model.story_map import StoryMap

# The key a render order hands a worker process a thin slice under, its story map in Stories' JSON format.
_THIN_SLICE_ORDER = "thin_slice"


def drawn_key(files: list[Path]) -> tuple[str, ...]:
    """The key the story map the graph holds of files is made by while the graph is held still (*HeldStill*), each file
    by its whole path, so the map an edit loaded and the map each drawing's render draws are found as one."""
    return ("story map", *(str(Path(file).resolve()) for file in files))


class ThinSlicedMap:
    """A story map read with the increments of the thin slice beside it, to be drawn as that thin slice: one lane for
    each increment, holding the stories it delivers under their sub-epics. A render of ``thin-slice.md`` to a drawing
    draws this, so the drawing shows the increments rather than the thin slice's headings read as epics."""

    def __init__(self, story_map: StoryMap) -> None:
        self.story_map = story_map

    def semantic_type(self) -> str:
        return "ThinSlice"

    def drawn_by(self, diagram: type[DiagramStoryMap], written: Written) -> str:
        """Its increments drawn in the format of diagram, a story model that draws thin slices, over the drawing
        written holds, whose layout it keeps."""
        return diagram().copy_of(self.story_map).render_thin_slice(written)


class EpicDrawnAlone:
    """The epic at path, at the top of story_map, to be drawn alone over a drawing of the map, each of its cells placed
    where a drawing of the whole map places it (``DiagramStoryMap.render_alone``)."""

    def __init__(self, story_map: StoryMap, path: str) -> None:
        self.story_map = story_map
        self.path = path

    def semantic_type(self) -> str:
        return self.story_map.semantic_type()


class StoriesFormats(PracticeFormats):
    """The formats Stories reads and writes. Every render of Stories files draws the story map the session's knowledge
    graph holds of them: a story test in code carries its epic and sub-epic only in its folders, under the story map
    that names them, so it is drawn on that map; and the TypeScript format is made with the folder of the step library
    its story tests import."""

    # The graph's reading of Stories keeps the whole story map its story tests in code write, so a render from them
    # converts the map the graph drew and never reads the code.
    graph_holds_code = True
    # The graph's reading of Stories reads a story map drawn in draw.io as a map of its own, so a drawing read back
    # draws the map the graph read from it. A board it does not read draws nothing from the graph, and is read as text.
    graph_reads_drawings = True

    @property
    def adapter_settings(self) -> dict[str, Any]:
        """The folder story tests are written under, the project's story_tests, where the scenarios and acceptance
        tests fidelities declare them, and the step library folder a pattern names for the script formats."""
        return {**super().adapter_settings, "tests_root": STORY_TESTS_FOLDER, "story_test_folder": self._practice.story_test_folder}

    def draws_from_graph(self, format: Format, files: list[Path]) -> bool:
        """Whether a render of files into format takes the story map the graph holds of them: into a format that draws
        links; of story tests in code, or of scenarios files to code, on their map; and of a thin slice to a diagram.
        A drawing of a story map whose markdown sits beside it is read from the drawing itself: the graph reads that map
        from its markdown (``preferred_maps``), so it holds nothing a person changed in the drawing, such as a card
        renamed or dragged under another sub-epic."""
        if self._drawn_beside_its_markdown(files):
            return False
        return super().draws_from_graph(format, files) or self._on_their_map(format, files) or self._draws_thin_slice(format, files)

    def _drawn_beside_its_markdown(self, files: list[Path]) -> bool:
        """Whether files are story maps in a format other than markdown, each with the markdown of the same map beside
        it, which the graph reads that map from instead."""
        return bool(files) and all(
            is_story_map_file(file) and file.with_suffix(".md").is_file() and file not in preferred_maps([file, file.with_suffix(".md")])
            for file in map(Path, files)
        )

    def drawn_in(self, graph: Any, files: list[Path]) -> StoryMap | None:
        """The story map graph's Stories nodes hold of files, each epic and story carrying the links its node gives it
        (*GraphStoryMap*); none when graph reads no Stories, or holds no node of the files."""
        tree = StoryTree.of_graph(graph)
        if tree is None:
            return None
        # Made once for every drawing an edit renders while the graph is held still (*HeldStill*); each render copies it.
        drawn = HeldStill.made(drawn_key(files), lambda: GraphStoryMap(tree, files, self._practice.session.checkout.root).story_map())
        return drawn if drawn.epics else None

    def drawn_for(self, format: Format, graph: Any, files: list[Path]) -> StoryMap | ThinSlicedMap | None:
        """The story map graph holds of files as a render into format draws it: a thin slice drawn as a diagram, as the
        increments of the story map beside it (*ThinSlicedMap*); story tests in code, or scenarios files rendered to
        code, on their map (``GraphStoryMap.on_their_map``); any other files as ``drawn_in`` draws them."""
        tree = StoryTree.of_graph(graph)
        if tree is None:
            return None
        project = self._practice.session.checkout.root
        if self._draws_thin_slice(format, files):
            story_map = StoryMapFiles(files[0].parent).nearest()
            drawn = HeldStill.made(drawn_key([story_map]), lambda: GraphStoryMap(tree, [story_map], project).story_map()) if story_map is not None else None
            return ThinSlicedMap(drawn) if drawn is not None and drawn.epics else None
        if self._on_their_map(format, files):
            drawn = GraphStoryMap(tree, [file for file in files if not is_story_map_file(file)], project).on_their_map()
            return drawn if drawn.epics else None
        return self.drawn_in(graph, files)

    def drawn_parts(self, drawn: StoryMap | ThinSlicedMap) -> tuple[DrawnPart, ...]:
        """Every epic, sub-epic and story of drawn as a drawing shows it, and each increment's stories when it is drawn as
        a thin slice: a story's name is written only on its own cells and its lane cards, an epic's on its own bar, and
        nothing is laid out by a name no other part has (*DrawnMap*)."""
        return self._drawn_map(drawn).parts()

    def part_drawn(self, drawn: StoryMap | ThinSlicedMap, path: str) -> StoryMap | ThinSlicedMap:
        """The part of drawn that holds the node at path, drawn as drawn is (*DrawnMap* ``part_at``)."""
        part = self._drawn_map(drawn).part_at(path)
        return ThinSlicedMap(part) if isinstance(drawn, ThinSlicedMap) else part

    def part_drawn_alone(self, drawn: StoryMap | ThinSlicedMap, path: str) -> EpicDrawnAlone | None:
        """The epic at path, at the top of drawn, drawn alone where a drawing of the whole map places it
        (*EpicDrawnAlone*), from a copy of drawn holding only what a drawing shows (*DrawnMap* ``shown``); none for a thin
        slice, whose lanes place each story by the epics and increments around it."""
        if isinstance(drawn, ThinSlicedMap) or not any(epic.read_path == path for epic in drawn.epics):
            return None
        # Made once for every drawing an edit draws while the graph is held still (*HeldStill*).
        return EpicDrawnAlone(HeldStill.made(("story map shown", id(drawn)), lambda: DrawnMap(drawn, with_slice=False).shown()), path)

    def _drawn_map(self, drawn: StoryMap | ThinSlicedMap) -> DrawnMap:
        return DrawnMap(drawn.story_map, with_slice=True) if isinstance(drawn, ThinSlicedMap) else DrawnMap(drawn, with_slice=False)

    def drawn_order(self, model: Any) -> str:
        """model, drawn from the graph, as a render's worker process is handed it; a thin slice as its story map, under
        the key that says it is drawn as its increments' lanes."""
        if isinstance(model, ThinSlicedMap):
            return json.dumps({_THIN_SLICE_ORDER: json.loads(super().drawn_order(model.story_map))})
        return super().drawn_order(model)

    def drawn_from_order(self, text: str, request: RenderRequest) -> Any:
        """The model drawn from the graph that text, a render order's, hands a worker process: a thin slice when the
        order hands one under its key."""
        handed = json.loads(text)
        if isinstance(handed, dict) and _THIN_SLICE_ORDER in handed:
            return ThinSlicedMap(super().drawn_from_order(json.dumps(handed[_THIN_SLICE_ORDER]), request))
        return super().drawn_from_order(text, request)

    def render(self, request: RenderRequest) -> Rendered:
        """What request renders to; a thin slice drawn from the graph is drawn as its increments' lanes, and story
        tests in code rendered to markdown, at a fidelity that declares a scenarios file for each story, are
        written as those files, each by the path the fidelity declares for it."""
        if isinstance(request.drawn, ThinSlicedMap):
            diagram = self.adapter_class(request.format)
            return Rendered(request.format, request.drawn.drawn_by(diagram, request.written), layout_kept=diagram.keeps_thin_slice_layout)
        if isinstance(request.drawn, EpicDrawnAlone):
            drawn = request.drawn
            return Rendered(request.format, self.adapter(request.format).render_alone(drawn.story_map, drawn.path, request.written), layout_kept=self._keeps_layout(request.format))
        if self._writes_scenarios_files(request):
            model = request.drawn if request.drawn is not None else self._object_model(request.content, request.source_format)
            markdown = self.adapter(request.format).copy_of(model)
            return Rendered(request.format, markdown.scenarios_files(STORY_TESTS_FOLDER))
        rendered = super().render(request)
        if not self._keeps_layout(request.format):
            return rendered
        return Rendered(rendered.format, rendered.content, layout_kept=True, unlinked=rendered.unlinked, unjoined=rendered.unjoined, rewritten=rendered.rewritten)

    def _keeps_layout(self, format: Format) -> bool:
        """Whether a story map drawn in format places the cells of the drawing it is drawn over itself, so the save
        leaves each where the render put it, rather than back where the old drawing had a card the markdown has since
        moved."""
        diagram = self.adapter_class(format)
        return isinstance(diagram, type) and issubclass(diagram, DiagramStoryMap) and diagram.keeps_story_map_layout

    def _writes_scenarios_files(self, request: RenderRequest) -> bool:
        """Whether request renders story tests in code to the scenarios files of their stories: a render from code to
        markdown, at a fidelity whose markdown paths name a story's own scenarios file."""
        if request.format != "markdown" or not request.source_format.is_code or request.fidelity is None:
            return False
        declared = request.fidelity.declared.outputs.get("markdown", [])
        return any(str(path).endswith(STORY_FILE_SUFFIXES) for path in ([declared] if isinstance(declared, str) else declared))

    def _on_their_map(self, format: Format, files: list[Path]) -> bool:
        """Whether files are drawn on their map: story tests in code, or scenarios markdown files (or folders of them)
        rendered to code, whose story tests are named for their epic and sub-epic; a story map named with them is the
        map they are drawn on, whose other stories are left out."""
        written = [file for file in files if not is_story_map_file(file)]
        if not written:
            return False
        return all(self._holds_code(file) for file in written) or (format.is_code and all(self._holds_scenarios(file) for file in written))

    def _holds_code(self, file: Path) -> bool:
        """Whether file is a story test in code, or is a folder holding one and no markdown."""
        found = [each for each in sorted(file.rglob("*")) if each.is_file()] if file.is_dir() else [file]
        readers = self._practice.story_files(self._practice.session.checkout.root).code_readers
        tests = [each for each in found if any(reader.is_story_file(each.as_posix()) for reader in readers)]
        return bool(tests) and not any(each.suffix.lower() == ".md" for each in found)

    def _holds_scenarios(self, file: Path) -> bool:
        """Whether file is a scenarios markdown file, or a folder holding markdown files that are all scenarios files."""
        found = sorted(file.rglob("*.md")) if file.is_dir() else [file]
        return bool(found) and all(each.name.endswith(STORY_FILE_SUFFIXES) and each.suffix.lower() == ".md" for each in found)

    def _draws_thin_slice(self, format: Format, files: list[Path]) -> bool:
        """Whether a render into format draws the thin slice named first as its increments' lanes: format draws thin
        slices, and the first file named is a thin slice, the one the drawing is saved for (thin-slice.drawio for
        thin-slice.md), whatever else is named with it, most often its own story map: drawing the plain map instead
        would save it under the thin slice's name."""
        draws = format in self and issubclass(self.adapter_class(format), DiagramStoryMap)
        return draws and bool(files) and files[0].name in THIN_SLICING_FILES
