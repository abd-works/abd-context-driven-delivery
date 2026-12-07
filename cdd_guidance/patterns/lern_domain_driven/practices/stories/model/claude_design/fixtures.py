"""LERN canvas fixtures: the shared stories and their example fixtures, bundled to run on a Claude Design canvas.

A canvas screen's *Load from fixture* calls ``CanvasFixtures.load(story, scenario)`` with the story's and the scenario's
paths: every in-memory repository is emptied and the scenario's Givens run through the real story runtime, so the
screen draws what the story set up. The bundle knows each story and scenario by its path on the story map, which the
shared story file's folders under ``story_tests`` and the call's name give (``story_path_in``), read with the Stories
practice's TypeScript story reader, never by matching its name against another story's: the build hands the bundle each
shared story file with each story call written as ``shareStory.identified(path)(…)`` and each scenario call as
``scenario.identified(path, outline)(…)``, so the story runtime registers the call by its path.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path, PurePosixPath
from typing import Dict, Iterable, List

from cdd_guidance.patterns.lern_domain_driven.lern_domain_driven import LernDomainDriven
from cdd_guidance.patterns.lern_domain_driven.practices.stories.model.claude_design.story_runtime import StoryRuntimeContract
from cdd_guidance.practices.stories.model.story_map import scenario_local_name
from cdd_guidance.practices.stories.model.story_map_files import story_path_in
from cdd_guidance.practices.stories.model.typescript.typescript_story_map import TypeScriptStoryMap
from cdd_guidance.practices.ux.model.claude_design.story_canvas import ClaudeDesignStoryMap

_HERE = Path(__file__).resolve().parent
_ENTRY_TEMPLATE = _HERE / "canvas-fixtures.ts"
_BUILD_SCRIPT = _HERE / "build-canvas-fixtures.mjs"
# The real expect the test build bundles in place of vitest's, copied beside the build script, which reaches it there.
_REAL_EXPECT = _HERE / "canvas-expect.mjs"
# The scenario call a line opens: the first ``scenario(`` on it that is not part of a longer name.
_SCENARIO_CALL = re.compile(r"(?<![\w.$])scenario\(")
# The story call a line opens: the first ``shareStory(`` on it.
_STORY_CALL = re.compile(r"(?<![\w.$])shareStory\(")


class LernCanvasFixtures:
    """Builds ``canvas-fixtures.js`` from a LERN workspace's ``*.story.shared.ts`` files."""

    tests_folder = "tests"
    work_folder = ".temp/canvas-fixtures"
    shared_story_glob = "*.story.shared.ts"
    examples_glob = "*.examples.ts"
    seed_pastes_module = "test-utils/seed-overlay/seed-pastes"
    # The test build, beside the screens' bundle, by the name the story explorer's Test button loads it by.
    tests_bundle = PurePosixPath(ClaudeDesignStoryMap.tests_script).name
    # Each shared story file with its identified scenario calls, beside the entry, which the bundle loads in its place.
    identified_file = "identified-stories.json"

    def __init__(self, workspace: str | Path, story_test_folder: str | None = None, resettables: Iterable[str] = ()) -> None:
        """*resettables*: ``module#export`` names (module relative to the workspace, without .ts) of other test state
        whose ``_reset()`` must run with the repositories' on every load — gateways, clocks. story_test_folder is the
        step library the bundle runs, the LERN pattern's own unless the workspace keeps it elsewhere, so the bundle runs
        the same story runtime the tests do."""
        self.workspace = Path(workspace)
        self.story_test_folder = story_test_folder or LernDomainDriven.story_test_folder
        self.resettables = list(resettables)
        self.runtime = StoryRuntimeContract(self.workspace, self.story_test_folder)

    def shared_story_files(self) -> List[Path]:
        return sorted((self.workspace / self.tests_folder).rglob(self.shared_story_glob))

    def example_files(self) -> List[Path]:
        return sorted((self.workspace / self.tests_folder).rglob(self.examples_glob))

    def entry(self, story_paths: Iterable[str]) -> str:
        """The bundle's entry: the story runtime, the domain repositories, every shared story, and the stories at
        story_paths, each with its scenarios by path (*written*)."""
        work = self.workspace / self.work_folder
        imports = [f"import '{self._relative(work, path)}';" for path in self.shared_story_files()]
        examples = [f"import * as examples{index} from '{self._relative(work, path)}';" for index, path in enumerate(self.example_files())]
        modules = ", ".join(f"examples{index}" for index in range(len(examples)))
        return (_ENTRY_TEMPLATE.read_text(encoding="utf-8")
                .replace("__STORY_TEST__", self._relative(work, self.workspace / self.story_test_folder))
                .replace("__IMPORTS__", "\n".join(imports))
                .replace("__EXAMPLES__", "\n".join(examples))
                .replace("__EXAMPLE_MODULES__", modules)
                .replace("__SEED_PASTES__", self._seed_pastes(work))
                .replace("__RESETTABLE_IMPORTS__", "\n".join(self._resettable_imports(work)))
                .replace("__RESETTABLES__", ", ".join(f"resettable{index}" for index in range(len(self.resettables))))
                .replace("__STORIES__", json.dumps(self.written(story_paths), ensure_ascii=False)))

    def written(self, story_paths: Iterable[str]) -> List[str]:
        """Each path of story_paths whose story a shared story file writes, in story_paths' order; the bundle plays each
        by that path. A story no shared file writes is left out."""
        found = {path for calls in self._calls().values() for path, _ in calls.stories.values()}
        return [path for path in story_paths if path in found]

    def identified_sources(self) -> Dict[Path, str]:
        """Each shared story file's text with each story call written as ``shareStory.identified('<path>')(`` and each
        scenario call as ``scenario.identified('<path>', <outline>)(``, so the story runtime registers each call by the
        path of the node it writes; outline is true for a call the reader reads as an outline, which runs once for each
        of its rows. A file outside ``story_tests``, whose folders name no epic, is left as it is written."""
        sources: Dict[Path, str] = {}
        for file, calls in self._calls().items():
            lines = file.read_text(encoding="utf-8").split("\n")
            for index, (path, _) in calls.stories.items():
                lines[index] = _STORY_CALL.sub(f"shareStory.identified('{path}')(", lines[index], count=1)
            for index, (path, outline) in calls.scenarios.items():
                lines[index] = _SCENARIO_CALL.sub(f"scenario.identified('{path}', {'true' if outline else 'false'})(", lines[index], count=1)
            sources[file] = "\n".join(lines)
        return sources

    def _calls(self) -> Dict[Path, "_SharedCalls"]:
        """For each shared story file, its story and scenario calls by the index of the line each opens on, with the
        path of the node each writes."""
        reader = TypeScriptStoryMap()
        found: Dict[Path, _SharedCalls] = {}
        for file in self.shared_story_files():
            named = file.relative_to(self.workspace).as_posix()
            calls = found[file] = _SharedCalls()
            for story in reader.story_file(named, file.read_text(encoding="utf-8")).stories:
                story_path = story_path_in(named, story.name)
                if not story_path or story.source is None:
                    continue
                calls.stories[story.source.start_line - 1] = (story_path, False)
                for scenario in story.scenarios:
                    if scenario.source is not None:
                        calls.scenarios[scenario.source.start_line - 1] = (f"{story_path}/{scenario_local_name(scenario.name)}", "${" in scenario.name)
        return found

    def check(self) -> None:
        """Stop with *StoryRuntimeMissing*, a *FixturesNotBuilt*, naming each piece missing, when the workspace's step
        library lacks the story runtime contract (StoryRuntimeContract)."""
        self.runtime.check()

    def build(self, story_paths: Iterable[str], out_file: str | Path) -> Path:
        """Write the entry beside the workspace's sources and bundle it twice with esbuild: to *out_file* for the
        screens, with a no-op expect, and to ``tests_bundle`` beside it as the test build, whose real expect runs the
        scenarios' Thens for the explorer's Test button and adds about half again to the bundle. Stops first, naming
        what is missing, when the workspace's step library lacks the story runtime contract (StoryRuntimeContract): a
        bundle built without it skips every action and hands the screens nothing."""
        self.check()
        work = self.workspace / self.work_folder
        work.mkdir(parents=True, exist_ok=True)
        entry = work / "canvas-fixtures.ts"
        entry.write_text(self.entry(story_paths), encoding="utf-8")
        identified = {os.path.normcase(str(path.resolve())): text for path, text in self.identified_sources().items()}
        (work / self.identified_file).write_text(json.dumps(identified, ensure_ascii=False), encoding="utf-8")
        for source in (_BUILD_SCRIPT, _REAL_EXPECT):
            shutil.copyfile(source, work / source.name)
        out = Path(out_file).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        self._bundle(entry, out)
        self._bundle(entry, out.with_name(self.tests_bundle), "--test")
        return out

    def _bundle(self, entry: Path, out: Path, *mode: str) -> None:
        script = entry.with_name(_BUILD_SCRIPT.name)
        subprocess.run(["node", str(script), str(entry), str(out), *mode], cwd=self.workspace, check=True,
                       shell=os.name == "nt", capture_output=True, text=True)

    def _seed_pastes(self, work: Path) -> str:
        """Dev mode's seed pastes, when the workspace has them; otherwise no screen has any."""
        module = self.workspace / f"{self.seed_pastes_module}.ts"
        if module.is_file():
            return f"import {{ seedPastes }} from '{self._relative(work, module)}';"
        return "const seedPastes = (): unknown[] => [];"

    def _resettable_imports(self, work: Path) -> List[str]:
        imports = []
        for index, name in enumerate(self.resettables):
            module, export = name.split("#")
            imports.append(f"import {{ {export} as resettable{index} }} from '{self._relative(work, self.workspace / module)}';")
        return imports

    def _relative(self, start: Path, target: Path) -> str:
        relative = Path(os.path.relpath(target, start)).as_posix()
        relative = relative.removesuffix(".ts")
        return relative if relative.startswith(".") else f"./{relative}"


class _SharedCalls:
    """The story and scenario calls of one shared story file, each by the index of the line it opens on, with the path
    of the node it writes and whether it is an outline."""

    def __init__(self) -> None:
        self.stories: Dict[int, tuple] = {}
        self.scenarios: Dict[int, tuple] = {}
