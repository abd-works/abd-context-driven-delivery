"""ProjectGuidelines: the guidelines one project works with, each read from the project's own guidelines folder when it
keeps one there, else from CDD's: those its ``.context/config.json`` lists, else those CDD's own config lists, else all."""
from __future__ import annotations

import hashlib
import importlib
import importlib.machinery
import sys
import threading
import types
from pathlib import Path
from typing import Iterable

from harness.agent_tools.agent_tools import AgentToolSet
from harness.annotations.name import Name
from harness.installation.context_config import ContextConfig, MalformedContextConfigError

# The prefix of the package each project's guidelines folder is imported as, followed by a digest of the folder's path.
PACKAGE_PREFIX = "cdd_project_guidelines_"
# The folder a project's own guideline installs under, the one CDD's shipped patterns install under
# (``cdd_guidance/patterns``), so its skill and rules sit beside theirs.
INSTALLED_UNDER = "patterns"
# The CDD checkout this code runs from, whose own ``.context/config.json`` lists the guidelines a project uses when its
# own config lists none.
CDD_ROOT = Path(__file__).resolve().parents[2]
# Each guideline CDD renamed, from the name a project's config may still list to the name CDD gives it now, so an
# install can tell the person what to write in its place.
RENAMED_GUIDELINES = {"cdd_web_domain_access": "cdd_architecture"}


def guideline_name(toolset_class: type) -> str:
    """The guideline a toolset class is, such as ``lern_domain_driven``: its ``pattern``; empty for a class that is no
    guideline, as most toolsets are."""
    return str(getattr(toolset_class, "pattern", "") or "").strip()


class GuidelineUnloadable(Exception):  # id:cl-fonopw
    """A guideline in a project's guidelines folder whose module cannot be imported, such as one with a syntax error. It
    names the module's file, so the person sees which project and which guideline to repair."""

    def __init__(self, module_file: Path, cause: BaseException) -> None:
        super().__init__(f"{module_file}: {type(cause).__name__}: {cause}")
        self.module_file = module_file
        self.cause = cause


class GuidelineNotFound:
    """A name a project's ``guidelines`` list writes that matches no guideline and no practice CDD has, such as one CDD
    renamed or a misspelt one. The project works without it, so an install reports it rather than drop it unsaid."""

    def __init__(self, name: str, config_path: Path) -> None:
        self.name = name
        """The name as the list writes it."""
        self.config_path = config_path
        self.renamed_to = RENAMED_GUIDELINES.get(Name(name).snake, "")
        """The guideline's name now, when CDD renamed it; empty otherwise."""

    @property
    def notice(self) -> str:
        """One line naming the config, the name, and what to do about it."""
        if self.renamed_to:
            return (
                f"{self.config_path} lists the guideline {self.name}, which CDD renamed {self.renamed_to}; write "
                f"{self.renamed_to} in its place, or nothing of it is installed"
            )
        return f"{self.config_path} lists the guideline {self.name}, which CDD does not have; correct or remove it"


class GuidelinesFolder:  # id:cl-9alvll
    """The folder a project keeps its own guidelines in, each a subfolder laid out like a pattern CDD ships
    (``<name>/<name>.py`` defining the class whose ``pattern`` is ``name``, ``<name>.md``, ``practices/``,
    ``templates/``). The folder is imported as a package of its own, named from its path, so two projects' guidelines
    never share a module, and a pattern's rules are imported from its folder by package name, as a shipped pattern's
    are. A guideline whose module cannot be imported is left out and kept in ``unloadable``, so the others still load
    and each reader decides whether it stops or goes on, as *RepositoryToolsets* does for the checkout's toolsets."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder.resolve()
        self.package = PACKAGE_PREFIX + hashlib.sha1(str(self.folder).casefold().encode("utf-8")).hexdigest()[:12]
        self._classes: list[type] | None = None
        self._unloadable: list[GuidelineUnloadable] = []
        self._lock = threading.Lock()

    @property
    def classes(self) -> list[type]:
        """The guideline class each subfolder's module of the same name defines, in folder name order, each imported once
        while the process runs; a subfolder with no such module, such as one that holds only what its guidelines share,
        gives none, and one whose module cannot be imported gives none and is kept in ``unloadable``."""
        with self._lock:
            if self._classes is None:
                self._classes = self._imported()
            return list(self._classes)

    @property
    def unloadable(self) -> list[GuidelineUnloadable]:
        """Each guideline of the folder whose module could not be imported, with its cause."""
        self.classes
        return list(self._unloadable)

    def _imported(self) -> list[type]:
        if not self.folder.is_dir():
            return []
        self.ensure_package()
        found: list[type] = []
        for entry in sorted(self.folder.iterdir()):
            module_file = entry / f"{entry.name}.py"
            if not entry.is_dir() or entry.name.startswith((".", "_")) or not module_file.is_file():
                continue
            try:
                module = importlib.import_module(f"{self.package}.{entry.name}.{entry.name}")
            except AgentToolSet.LOAD_FAILURES as cause:
                self._unloadable.append(GuidelineUnloadable(module_file, cause))
                continue
            found += [value for value in vars(module).values() if isinstance(value, type) and value.__module__ == module.__name__ and guideline_name(value) == entry.name]
        return found

    def forget_imports(self) -> None:
        """Forget the folder's package and every module imported from it, so the folder is imported as its files are
        now the next time it is asked: a restart of the cdd server, which runs code as it is now, calls it."""
        with self._lock:
            for name in [name for name in sys.modules if name == self.package or name.startswith(f"{self.package}.")]:
                del sys.modules[name]
            self._classes = None
            self._unloadable = []

    def ensure_package(self) -> str:
        """Make the folder importable as its package, the first time it is asked, and answer the package's name: a graph
        build's worker process asks before it imports the modules its order names."""
        if self.package not in sys.modules:
            spec = importlib.machinery.ModuleSpec(self.package, None, is_package=True)
            spec.submodule_search_locations = [str(self.folder)]
            package = types.ModuleType(self.package)
            package.__spec__ = spec
            package.__path__ = [str(self.folder)]
            package.__package__ = self.package
            sys.modules[self.package] = package
        return self.package


class ProjectGuidelines:  # id:cl-6m0app
    """The guidelines one project works with, as its ``.context/config.json`` says: ``guidelines`` lists the ones it
    uses, and ``guidelines_folder`` names a folder of the project holding guidelines of its own. Each listed guideline
    is read from that folder when the project keeps it there, else from CDD's; one the list leaves out is used nowhere,
    neither listed, applied, chosen, nor installed. A project with no list uses those CDD's own config lists, and with
    neither list every guideline CDD ships and its own.
    Each project is read for itself: the cdd server answers several projects, and one project's guidelines never reach
    another's."""

    FOLDER_KEY = "guidelines_folder"

    def __init__(self, root: Path | str, held: HeldProjectGuidelines) -> None:
        self.config = ContextConfig(root)
        self._held = held

    @property
    def root(self) -> Path:
        return self.config.root

    @property
    def folder(self) -> GuidelinesFolder | None:
        """The folder the project keeps its own guidelines in, as ``guidelines_folder`` names it from the project's root
        or absolutely; none when it names none."""
        named = str(self.config.load().get(self.FOLDER_KEY) or "").strip()
        return self._held.folder_at(self.root / named) if named else None

    @property
    def own_classes(self) -> list[type]:
        """The guideline classes the project keeps in its own folder, listed or not; one whose module cannot be imported
        is left out (``unloadable``)."""
        folder = self.folder
        return folder.classes if folder is not None else []

    @property
    def unloadable(self) -> list[GuidelineUnloadable]:
        """Each guideline the project keeps in its own folder whose module could not be imported."""
        folder = self.folder
        return folder.unloadable if folder is not None else []

    @property
    def choice(self) -> tuple:
        """What decides which guidelines the project works with, as its files say now: its own list, CDD's list, and
        the guidelines folder it names; the error's text when its config cannot be read. Two reads give the same choice
        when they choose the same guidelines, so a reader that chose once, such as the cdd server's toolsets for the
        project, compares it to know when to choose again. Each config is read again only once it changes."""
        try:
            return (self.config.guidelines(), self._held.cdd_config.guidelines(), self.config.load().get(self.FOLDER_KEY))
        except MalformedContextConfigError as unreadable:
            return (str(unreadable),)

    def uses(self, name: str) -> bool:
        """Whether the project uses the guideline called name: its own config's list decides, else CDD's, else every
        guideline is used."""
        for config in (self.config, self._held.cdd_config):
            if config.guidelines() is not None:
                return config.uses_guideline(name)
        return True

    def works_with(self, guideline: type) -> bool:
        """Whether the project works with the guideline class: it uses the guideline's name (``uses``), and the class
        is the one it works with under that name, its own copy when it keeps one, else the shipped one (``chosen``).
        A class that is no guideline is no question of guidelines, so the project works with it."""
        return guideline in self.chosen([guideline]) if guideline_name(guideline) else True

    def chosen(self, shipped: Iterable[type]) -> list[type]:
        """The guideline classes the project works with, one for each name it uses: the project's own copy when it keeps
        one, else the one CDD ships, never both."""
        by_name: dict[str, type] = {guideline_name(each): each for each in shipped}
        by_name.update({guideline_name(each): each for each in self.own_classes})
        return [each for name, each in by_name.items() if name and self.uses(name)]

    def not_found(self, toolsets: Iterable[type]) -> list[GuidelineNotFound]:
        """Each name the project's own ``guidelines`` list writes that matches none of toolsets, the classes of the
        repository's toolsets, by its guideline name or its class's name (a practice, such as ``Ddd``, is listed as
        ``ddd``), nor a guideline the project keeps in its own folder; none when the project lists none of its own."""
        listed = self.config.guidelines()
        if listed is None:
            return []
        known = {Name(guideline_name(each)).snake for each in [*toolsets, *self.own_classes]}
        known |= {Name(each.__name__).snake for each in toolsets}
        return [GuidelineNotFound(name, self.config.path) for name in listed if Name(name).snake not in known]

    def toolsets(self, shipped: Iterable[type]) -> list[type]:
        """The toolset classes an install into the project publishes: each of shipped that is no guideline, then the
        guidelines the project works with (``chosen``)."""
        shipped = list(shipped)
        return [*(each for each in shipped if not guideline_name(each)), *self.chosen(each for each in shipped if guideline_name(each))]


class HeldProjectGuidelines:
    """The guidelines of each project the process has asked about, each made once, and each guidelines folder imported
    once: a module is imported once per process, so the folders that hold them are held once per process too."""

    def __init__(self, cdd_root: Path = CDD_ROOT) -> None:
        self.cdd_config = ContextConfig(cdd_root)
        self._projects: dict[Path, ProjectGuidelines] = {}
        self._folders: dict[Path, GuidelinesFolder] = {}
        self._lock = threading.Lock()

    def of(self, root: Path | str) -> ProjectGuidelines:
        """The guidelines of the project at root; its config file is read again once it changes."""
        resolved = Path(root).resolve()
        with self._lock:
            if resolved not in self._projects:
                self._projects[resolved] = ProjectGuidelines(resolved, self)
            return self._projects[resolved]

    def installs_from(self, folder: Path) -> Path | None:
        """The folder a guideline defined in folder installs from, ``patterns/<name>`` as a shipped pattern does, when
        folder is a guideline in a project's guidelines folder; none for any other folder."""
        resolved = folder.resolve()
        with self._lock:
            held = resolved.parent in self._folders
        return Path(INSTALLED_UNDER) / resolved.name if held else None

    def forget_imports(self) -> None:
        """Forget every guidelines folder this process imported (``GuidelinesFolder.forget_imports``), so each project's
        own guidelines are imported again as their files are now."""
        with self._lock:
            folders = list(self._folders.values())
        for folder in folders:
            folder.forget_imports()

    def folder_at(self, path: Path) -> GuidelinesFolder:
        resolved = path.resolve()
        with self._lock:
            if resolved not in self._folders:
                self._folders[resolved] = GuidelinesFolder(resolved)
            return self._folders[resolved]


PROJECT_GUIDELINES = HeldProjectGuidelines()
