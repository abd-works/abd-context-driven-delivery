"""OldPathFolders and RenamedStoryNodes. An epic, sub-epic or story renamed on its story map keeps its scenarios files
and its story tests in code in the folder under story_tests that its old path names, since a rename changes the node at
its own fidelity only; the node warns of that folder (*FidelitiesDisagree*) until generating the next fidelity moves its
files. The edit raises the warning at once, and every read of the Stories practice raises it again from the renames the
session's change log keeps, so the warning outlives a graph built again from the files. Each folder and node is joined
by the paths the change log wrote, never by a name."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Iterable

from harness.annotations.name import Name
from harness.graph.fidelities_disagree import FidelitiesDisagree

from cdd_guidance.practices.stories.model.story_map_files import CONTEXT_FOLDER, STORY_FILE_SUFFIXES, STORY_TESTS_FOLDER

if TYPE_CHECKING:
    from harness.graph.change_log import NodeChange
    from harness.graph.graph import Node

    from cdd_guidance.practices.stories.model.project_story_files import ProjectStoryFiles

# The Stories nodes a story map names by a path made of their names: a sub-epic is an Epic node under another.
_RENAMED_TYPES = ("Epic", "Story")
_STORIES = "stories"
_RENAME = "rename"


def story_tests_beside(story_map: Path) -> Path | None:
    """The folder a story map's story files sit in, named for the map's epics: the story_tests beside the map, or beside
    the .context that keeps it; none when there is none."""
    folder = story_map.parent
    candidates = [folder / STORY_TESTS_FOLDER, *([folder.parent / STORY_TESTS_FOLDER] if folder.name == CONTEXT_FOLDER else [])]
    return next((each for each in candidates if each.is_dir()), None)


class OldPathFolders:
    """The folders under a story map's story_tests that the old paths of its renamed nodes name, and the warning each
    renamed node keeps of them: for its scenarios files (the scenarios fidelity) and for its story tests in code (the
    acceptance_tests fidelity), each while that folder still holds one."""

    def __init__(self, story_files: ProjectStoryFiles, source_root: Path) -> None:
        self._story_files = story_files
        self._source_root = Path(source_root).resolve()

    def warned(self, node: Node, story_map: Path, old_path: str) -> None:
        """Warn on node, read from story_map and renamed from old_path, for each fidelity whose story files still sit in
        the folder old_path names under the map's story_tests; nothing when node is still at old_path or no such
        folder is there."""
        if node.path == old_path:
            return
        for fidelity, kept_in in self.kept_story_files(story_map, old_path):
            FidelitiesDisagree(node).raised(fidelity, kept_in)

    def kept_story_files(self, story_map: Path, old_path: str) -> list[tuple[str, str]]:
        """Each fidelity whose story files still sit in the folder old_path names under story_map's story_tests, with
        that folder from the project's root; none when no such folder is there."""
        story_tests = story_tests_beside(story_map)
        if story_tests is None or not (story_tests / old_path).is_dir():
            return []
        folder = story_tests / old_path
        kept_in = folder.resolve().relative_to(self._source_root).as_posix()
        names = [file.name for file in folder.rglob("*") if file.is_file()]
        code = tuple(reader.story_file_suffixes[0] for reader in self._story_files.code_readers)
        return [(fidelity, kept_in) for fidelity, suffixes in (("scenarios", STORY_FILE_SUFFIXES), ("acceptance_tests", code)) if any(name.endswith(suffixes) for name in names)]


class RenamedStoryNodes:
    """Each epic, sub-epic and story path a rename in the session's change log left behind, with the path the node it
    renamed is at now: the logged path with its last level made the kebab case of the logged name, followed through every
    later rename of the node or of a node above it."""

    def __init__(self, changes: Iterable[NodeChange]) -> None:
        self._changes = [change for change in changes if self._is_renamed_story_node(change)]

    def paths(self) -> list[tuple[str, str]]:
        """Each old path a rename left behind, with the path its node is at now, in the order the renames were made."""
        return [(old, now) for _, old, now in self.renames()]

    def renames(self) -> list[tuple[NodeChange, str, str]]:
        """Each rename that left an old path behind, with that path and the path its node is at now, in the order the
        renames were made."""
        followed: list[list] = []
        for change in self._changes:
            old, now = change.node_path, _renamed_path(change.node_path, change.arguments["name"])
            for each in followed:
                if each[2] == old or each[2].startswith(f"{old}/"):
                    each[2] = now + each[2][len(old):]
            followed.append([change, old, now])
        return [(change, old, now) for change, old, now in followed if old != now]

    @staticmethod
    def _is_renamed_story_node(change: NodeChange) -> bool:
        return change.practice == _STORIES and change.operation == _RENAME and change.node_type.rsplit(".", 1)[-1] in _RENAMED_TYPES and "name" in change.arguments


def _renamed_path(path: str, name: str) -> str:
    """path with its last level the kebab case of name, as the knowledge graph names a renamed epic or story."""
    parent = path.rsplit("/", 1)[0] if "/" in path else ""
    return "/".join(level for level in (parent, Name(name).kebab) if level)
