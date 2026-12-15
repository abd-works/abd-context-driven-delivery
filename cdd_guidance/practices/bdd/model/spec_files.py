"""SpecFiles. The file a spec is written in, added beside the specs a project has, moved to another place and taken away,
each written on disk and taken by the knowledge graph in place, with no other file read again."""

from __future__ import annotations

import os
import posixpath
from pathlib import Path
from typing import TYPE_CHECKING

from cdd_guidance.practices.bdd.model.spec_source import is_bdd_realization
from cdd_guidance.practices.stories.model.story_files_moved_in_graph import StoryFilesMovedInGraph
from cdd_guidance.practices.stories.model.story_folder_moved import relative_imports_moved
from harness.graph.file_lines import long_path
from harness.graph.moved_in_graph import MovedInGraph
from harness.graph.node_names import NodeNames
from harness.markdown.format import Format
from harness.process.file_swap import take_away

if TYPE_CHECKING:
    from cdd_guidance.practices.bdd.model.bdd_model import BddModel
    from harness.graph.file_texts import FileTexts
    from harness.graph.graph import Node


class SpecFileRefused(ValueError):
    """A spec is added at, or moved to, a file that cannot hold it: one already there, outside the project, in another
    language than the spec's, or not named as the project's specs are; the refusal says which."""

    def __init__(self, file: str, why: str) -> None:
        super().__init__(f"no spec can be written at {file}: {why}")
        self.file = file


class SpecFiles:
    """*SpecFiles* is what is done to the file of a spec, the one its tools named it by."""

    def __init__(self, spec: BddModel) -> None:
        self._spec = spec
        self._node = spec._graph_node
        self._reading = self._node.practice.reading
        self._root = Path(self._reading.in_graph.source_root)

    def added(self, file: str, describe: str) -> Node:
        """The graph's node of a new spec written at file, holding one describe called describe. A spec the graph does not
        take leaves neither its file nor a folder made for it, so the next try at the same place is not refused for a file
        no spec was read from."""
        relative = self._free(file)
        spec = self._node.practice.formats.for_file(self._root / relative).named(Path(relative).stem)
        spec.add_child("description", describe)
        text = self._node.practice.formats.for_file(self._root / relative).render(spec)
        made = [folder for folder in (self._root / relative).parents if not long_path(folder).exists()]
        long_path((self._root / relative).parent).mkdir(parents=True, exist_ok=True)
        try:
            self._write(relative, text)
            return self._reading.spec_added(relative)
        except Exception:
            self._taken_off_disk(relative)
            for folder in made:
                long_path(folder).rmdir()
            raise

    def moved(self, file: str) -> None:
        """Move the spec's file to file, and have the graph read it there."""
        was = self._spec.change_file
        relative = self._free(file)
        if Path(relative).suffix != Path(was).suffix:
            raise SpecFileRefused(file, f"the spec is written in {Path(was).suffix}, and a move keeps its language")
        old, new = self._root / was, self._root / relative
        text = "".join(self._texts.of(old))
        folders = [posixpath.dirname(each) for each in (was, relative)]
        moved = text if is_bdd_realization(old) or Format.from_extension(old.suffix).name == "python" else relative_imports_moved(text, *folders, was, relative)
        long_path(new.parent).mkdir(parents=True, exist_ok=True)
        os.replace(long_path(old), long_path(new))
        StoryFilesMovedInGraph(self._spec.persisted_on, [(old, new)], (old.parent, new.parent)).made()
        if moved != text:
            self._write(relative, moved)
        self._named_by_file(was, relative)
        self._spec._loaded_from = relative

    def removed(self) -> None:
        """Take the spec's file off the disk, and the spec off the graph."""
        file = self._spec.change_file
        MovedInGraph(self._reading.in_graph, self._node.source.file).removed(self._node.path)
        self._taken_off_disk(file)

    def _taken_off_disk(self, relative: str) -> None:
        """Take the file at relative off the disk, any write a batch holds of it made first, and keep it as gone, so a spec
        added there later is not refused as written over a person's own removal of the file."""
        self._texts.write_held()
        take_away(long_path(self._root / relative))
        self._texts.of(self._root / relative)

    def _named_by_file(self, was: str, now: str) -> None:
        """Call the spec by its file's new name, when its file's was what named it, and have each realization that draws
        it name its file where it is now."""
        if self._node.name == Path(was).stem:
            NodeNames(self._reading.in_graph).call(self._node, Path(now).stem)
        for place in self._node.places.values():
            if not is_bdd_realization(Path(place.file)) or place.file == now:
                continue
            lines = self._texts.of(self._root / place.file)
            comment, put = f"<!-- spec: {was} -->", f"<!-- spec: {now} -->"
            self._texts.write(self._root / place.file, [line.replace(comment, put) for line in lines])

    def _free(self, file: str) -> str:
        """file as a path from the project, refused when a spec cannot be written there (*SpecFileRefused*)."""
        path = Path(os.path.normpath(self._root / file))
        if not path.is_relative_to(os.path.normpath(self._root)):
            raise SpecFileRefused(file, "it is outside the project")
        if long_path(path).exists():
            raise SpecFileRefused(file, "a file is already there")
        if not is_bdd_realization(path) and not self._reading.reads_spec(path):
            raise SpecFileRefused(file, "the project's specs are not named so, such as cart_spec.py or cart.spec.ts")
        return path.relative_to(os.path.normpath(self._root)).as_posix()

    @property
    def _texts(self) -> FileTexts:
        return self._spec.persisted_on.file_texts

    def _write(self, relative: str, text: str) -> None:
        self._texts.write(self._root / relative, text.splitlines(keepends=True))
