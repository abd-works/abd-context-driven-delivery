"""The files one fidelity writes in a session, which the session makes for each fidelity (*Session.written_files_of*),
and where a file is published in Claude."""

from __future__ import annotations

import os
from functools import cache
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Callable, Iterable

from harness.design_canvas.versions import CanvasVersions
from harness.guidance.declared_outputs import DeclaredFile
from harness.installation.context_config import CONTEXT_FOLDER
from harness.markdown import format as markdown_format
from harness.process.answer_reads import HeldForAnswer
from harness.whiteboard import Whiteboard
from space.session.files.file_manager import DESIGN_CANVAS_KIND, WHITEBOARD_KIND, FileEntry, Publication

if TYPE_CHECKING:
    from harness.graph.practice_files import PracticeFiles
    from harness.guidance.guidance import FidelityGuidance, PracticeGuidance
    from harness.guidance.practice import Fidelity
    from space.session.session import Session

_OUTPUT_PATTERN_MARKS = {"*", "{"}
# The extensions of a code format that writes more than one kind of file; any other writes its format's own extension.
_CODE_EXTENSIONS = {"typescript": (".ts", ".tsx"), "javascript": (".js", ".jsx")}


def code_extensions(label: str) -> tuple[str, ...]:
    """The extensions of the files a code format such as python writes."""
    return _CODE_EXTENSIONS.get(markdown_format.Format(label).name, (markdown_format.Format(label).extension,))



class WrittenFiles:
    """The files one fidelity writes in a session: where it writes each format under its root, the files it declares
    there, whether any is there yet, and which the session's branch changed, so a page can show only those."""

    def __init__(self, output: Fidelity) -> None:
        self._output = output
        # Where it writes each format, worked out once for each answer: one board answer asks it for every action and
        # command of every ticket, and each asks the practice where every declared name lands under its root.
        self._output_paths = HeldForAnswer[dict[str, list[str]]]()

    @property
    def _fidelity(self) -> FidelityGuidance:
        return self._output.fidelity

    @property
    def _session(self) -> Session:
        return self._output.practice.session

    def output_paths(self) -> dict[str, list[str]]:
        """Where this fidelity writes each format in the session: its declared paths under its root. session.json can
        name a file per format for a single-file output. Worked out once for each answer the session gives, as what it
        reads from session.json is."""
        held = self._output_paths.get(self._session.answer, self._read_output_paths)
        return {label: list(paths) for label, paths in held.items()}

    def _read_output_paths(self) -> dict[str, list[str]]:
        chosen = self._output.fields.file_names
        # A file kept as a root holds no declared output: only a folder has paths under it.
        roots = [root for root in self._output.roots if not self._session.paths.is_file(root)]
        return {
            label: list(dict.fromkeys(path for root in roots for name in self._output_names(declared, chosen.get(label)) if (path := self._under_root(name, root))))
            for label, declared in self._fidelity.outputs.items()
        }

    def _listed_paths(self) -> dict[str, list[str]]:
        """The declared paths a page lists files by. A code format written as a folder for each module is listed by its
        folders alone, as the code the session worked on: the file it declares in that folder, such as
        ``{module}/{module}.py``, says where a render writes and is one of those files once the session changes it, so
        it is not searched for across every module."""
        folders = self._fidelity.declared.code_folders()
        return {label: [path for path in paths if path.endswith("/")] if label in folders else paths for label, paths in self.output_paths().items()}

    def files(self) -> dict[str, list[FileEntry]]:
        """The files this fidelity declares in the session, by format, each with its path from the project, whether it
        exists, and whether the session's branch changed it, so a page can show only the changed ones."""
        # Asking git what the branch changed is slow, so it is asked only once a file is there.
        changed = cache(self._session.session_files.branch_changes.files)
        output_paths = self._listed_paths()
        found = self._found_by_pattern(self._listed(path) for paths in output_paths.values() for path in paths)
        return {label: _once_each(entry for path in paths for entry in self._declared_files(label, path, changed, found)) for label, paths in output_paths.items()}

    def _found_by_pattern(self, declared: Iterable[DeclaredFile]) -> dict[str, list[Path]]:
        """The files each pattern among declared finds in the session's checkout, by its glob, all searched in one go; a
        path that names one file is looked at where it is, not searched for."""
        return self._session.session_files.find_each(file.glob for file in declared if not file.names_one_path)

    def holds(self, file: Path) -> bool:
        """Whether file, in the session's checkout, is one of this fidelity's, changed by the session or not: the
        session's sketch, a file one of its outputs names, or production code under a folder it writes code to, and either way one its practice
        claims, since a pattern such as DDD's ``{bounded_context}/{aggregate}/{aggregate}.py`` fits files of no domain.
        A page lists every file of the fidelities it shows. The session's sketch is every fidelity's, since it holds a
        section for each practice."""
        return bool(self.held_among([file]))

    def held_among(self, files: Iterable[Path]) -> list[Path]:
        """The files among files that are this fidelity's, each as ``holds`` decides it, asked in one go: a page asks
        every fidelity about every file under the session's root, some 6,000 on a whole repository, so the extensions
        it writes as code and the real paths of its roots are found once for all of them, not again for each file. A
        file the session's graph placed at another fidelity of the practice that declares it is that fidelity's, not
        this one's, and one it placed here needs no claim of the practice's; the practice's claim decides only the
        files the graph placed nowhere (``practice.files``). A practice whose files are placed by what they hold, such as
        UX, has a file it placed here held whatever the fidelity's declared paths call it, and a file its reading says
        holds none of its model held by none of its fidelities."""
        paths = self._session.paths
        code_suffixes = frozenset(extension for label in self._fidelity.declared.code_folders() for extension in code_extensions(label))
        roots = [_PathText(paths.resolved(root)) for root in self._output.roots] if code_suffixes else []
        practice = self._fidelity.practice_guidance
        placed = self._graph_files()
        files = list(files)
        candidates = [
            file for file in files
            if not paths.is_sketch(file)
            and not (placed is not None and self._listed_elsewhere(placed, file))
            and (self._placed_here_by_content(placed, file) or self._names_or_writes_code_to(file, code_suffixes, roots))
        ]
        placed_here = {file for file in candidates if placed is not None and placed.fidelity_of(file) == self._fidelity.name}
        # The practice is asked about every file it decides in one go, so one that reads them into the graph reads them together.
        claimed = set(practice.claims_among([file for file in candidates if file not in placed_here])) if practice is not None else set(candidates)
        kept = {file for file in candidates if (file in placed_here or file in claimed) and not (placed is not None and placed.holds_none_of(file))}
        return [file for file in files if paths.is_sketch(file) or file in kept]

    def _names_or_writes_code_to(self, file: Path, code_suffixes: frozenset[str], roots: list[_PathText]) -> bool:
        """Whether one of the fidelity's outputs names file, or file is production code in a format it writes as a
        folder per module, under one of roots, its real roots. The extension is looked at before the file's real path,
        which asks the file system, and that real path is found once for the session (``SessionPaths.resolved``), not
        again for every fidelity asked."""
        if self._fidelity.declared.includes(self._session.repo.path_from_top(file)):
            return True
        if file.suffix not in code_suffixes:
            return False
        real = _PathText(self._session.paths.resolved(file))
        return any(root.holds(real) for root in roots) and self._is_production_code(file.as_posix())

    def checks_after_edit(self, file: Path) -> bool:
        """Whether file, in the session's checkout, is this fidelity's to check after an edit: the fidelity the session's
        knowledge graph placed it at, as the graph reads the file now, or, for a file the graph placed at none, a
        fidelity one of whose declared outputs names it. The graph decides a file it placed, so a spec whose examples
        gained bodies is checked at development alone, though the pattern every BDD fidelity declares names it. The
        graph's placing is read from the nodes that name the file's lines alone, never from every file of the practice."""
        practice = self._held_practice()
        written_at = practice.reading.fidelity_of(file) if practice is not None else ""
        if written_at:
            return written_at == self._fidelity.name
        return self._fidelity.declared.includes(self._session.repo.path_from_top(file))

    def placed(self) -> list[Path]:
        """The files the session's knowledge graph placed at this fidelity from the nodes of its practice it read there
        (``FidelityGuidance.files``), whatever format; none before the graph reads the practice."""
        return self._fidelity.files if self._graph_files() is not None else []

    def every_file(self, format: str = "") -> list[Path]:
        """Every file this fidelity declares that is in the session's checkout, worked on by the session or not: what a
        reader links to, such as each acceptance test of a story; with format, only those it declares in that format."""
        repo = self._session.repo
        listed = [(label, self._listed(path)) for label, paths in self._listed_paths().items() if not format or label == format for path in paths]
        searched = self._found_by_pattern(declared for _label, declared in listed)
        found: list[Path] = []
        for label, declared in listed:
            named = [repo.root / declared.glob] if declared.names_one_path else self._found(label, declared, searched)
            found += [file for file in named if file.is_file()]
        return found

    def has_any(self, format: str) -> bool:
        """Whether a file of this fidelity's in format is in the session's checkout: one its outputs declare, or, for a
        code format it writes as a folder for each module, any file of that code under its roots."""
        if self.every_file(format):
            return True
        if format not in self._fidelity.declared.code_folders():
            return False
        roots = [self._session.repo.path_from_top(root.as_posix()) for root in self._output.roots]
        patterns = ["/".join(part for part in (root.strip("/."), "**", f"*{extension}") if part) for root in roots for extension in code_extensions(format)]
        return any(self._session.session_files.find_each(patterns).values())

    def saved_beside(self, source: Path, format: str) -> Path | None:
        """Where a render of the file at source into format is saved in the session: the file the fidelity's declared
        outputs place for it (``DeclaredOutputs.file_beside``), under the root of this fidelity that holds source. None
        when source is under none of its roots, or no file is placed for it."""
        resolved = source.resolve()
        for root in (root.resolve() for root in self._output.roots):
            if root in resolved.parents:
                placed = self._fidelity.declared.file_beside(resolved.relative_to(root).as_posix(), format)
                return root / placed if placed else None
        return None

    def files_to_review(self) -> dict[str, list[FileEntry]]:
        """The files a person reviews for the fidelity, by format: its own, or those of the fidelities of its practice it
        reviews files of, in the order it names them, each file once."""
        names = self._fidelity.reviews_files_of
        if not names:
            return self.files()
        practice = self._output.practice
        reviewed: dict[str, list[FileEntry]] = {}
        for name in names:
            fidelity = practice.guidance.fidelities.entries.get(name)
            for label, entries in (practice.of_fidelity(fidelity).written.files() if fidelity is not None else {}).items():
                known = {entry.path for entry in reviewed.get(label, [])}
                reviewed.setdefault(label, []).extend(entry for entry in entries if entry.path not in known)
        return reviewed

    def has_named_output(self) -> bool:
        """Whether a file this fidelity names by its whole path is there: one look each, quick enough for every read."""
        return any(self._exists(file) for _label, file in self._declared_outputs() if file.names_one_path)

    def has_found_output(self) -> bool:
        """Whether a pattern this fidelity declares finds a file, which searches the session's folders: slow enough that
        the board keeps the answer. A pattern counts only in a session with a folder of its own, since on the whole
        repository a pattern also finds other sessions' files."""
        if self._session.work_root == self._session.repo.root:
            return False
        patterns = [(label, file) for label, file in self._declared_outputs() if not file.names_one_path]
        searched = self._found_by_pattern(file for _label, file in patterns)
        return any(self._found(label, file, searched) for label, file in patterns)

    def _declared_outputs(self) -> list[tuple[str, DeclaredFile]]:
        return [(label, self._declared(path)) for label, paths in self._listed_paths().items() for path in paths]

    def _declared(self, path: str) -> DeclaredFile:
        """A declared path under this fidelity's root, as a path from the project."""
        return DeclaredFile(self._session.repo.path_from_top(path))

    def _listed(self, path: str) -> DeclaredFile:
        """A declared path as a page lists it. A session on the whole repository, such as main, holds every module's
        documents, so where this fidelity writes at the repository's own folder, a path in ``.context`` is searched for
        in every ``.context`` folder and the folders inside it, such as ``harness/.context/stories/story-map.md``, as
        its patterns already find its tests anywhere."""
        from_top = PurePosixPath(self._session.repo.path_from_top(path))
        if all(root.resolve() != self._session.repo.root.resolve() for root in self._output.roots) or from_top.parts[:1] != (CONTEXT_FOLDER,):
            return DeclaredFile(from_top.as_posix())
        return DeclaredFile(PurePosixPath("**", CONTEXT_FOLDER, "**", *from_top.parts[1:]).as_posix())

    def _declared_files(self, label: str, path: str, changed: Callable[[], set[Path]], searched: dict[str, list[Path]]) -> list[FileEntry]:
        """A declared path, or each file the fidelity declares where a pattern searches (searched holds what each
        pattern found), each marked when the session's branch changed it; a pattern that finds none lists nothing, a
        pattern being no file. A path widened to every ``.context`` folder that finds none lists the declared path
        itself, so a page still shows where it goes."""
        repo = self._session.repo
        if path.endswith("/") and markdown_format.Format(label).is_code:
            return self._code_under_roots(label, changed)
        listed, declared = self._listed(path), self._declared(path)
        found = [] if listed.names_one_path else self._found(label, listed, searched)
        if found:
            # A search names each file from the session's resolved workpath, so it is looked up as it is: resolving each
            # of thousands of files asked the disk once for each.
            return [FileEntry(repo.path_from_top(file), True, file in changed()).linked(publication_of(file)) for file in found]
        if declared.names_one_path:
            named = latest_version(repo.root / declared.glob)
            path = repo.path_from_top(named) if named.exists() else declared.glob
            return [FileEntry(path, named.exists(), named.exists() and named.resolve() in changed()).linked(publication_of(named))]
        return []

    def _code_under_roots(self, label: str, changed: Callable[[], set[Path]]) -> list[FileEntry]:
        """The code a fidelity that declares a folder per module writes, such as Clean Engineering's ``{module}/``: every
        file in that format under its roots, each marked when the session's branch changed it. A fidelity's files are
        all of them, and only the Changed filter narrows a page to the branch's changes. Specs, tests, and what only
        they use are the acceptance tests' and the development specs' files, not production code, so they are left out."""
        repo = self._session.repo
        roots = [root.resolve() for root in self._output.roots]
        extensions = code_extensions(label)
        # A root that is the top of the repository is named "" from it, so its pattern starts at "**", never at "/",
        # which a search reads as the top of the drive.
        patterns = [PurePosixPath(repo.path_from_top(root), "**", f"*{extension}").as_posix() for root in roots if root.is_dir() for extension in extensions]
        # A search names each file from the roots, resolved above, so it is looked up as it is: resolving each of
        # thousands of files asked the disk once for each.
        found = {file for files in self._session.session_files.find_each(patterns).values() for file in files}
        found |= {root for root in roots if root.is_file() and root.suffix in extensions}
        code = sorted(file for file in found if self._is_production_code(file.as_posix()))
        return [FileEntry(repo.path_from_top(file), True, file in changed()) for file in code]

    def _found(self, label: str, declared: DeclaredFile, searched: dict[str, list[Path]]) -> list[Path]:
        """The files a declared pattern names: each file the session's knowledge graph placed at this fidelity from the
        nodes of its practice it read there (``FidelityGuidance.files``), and each file the pattern's search found (searched, by
        glob) but the ones the graph placed at another fidelity of the practice that declares them. A file belongs to
        the fidelity its nodes say, whatever pattern it fits; for a practice whose files are placed by what they hold,
        such as UX, a file placed here in the format label is listed whatever the pattern calls it, and a file its
        reading says holds none of its model is left out. The search is kept for the files the practice's reading reads
        into no node, or has not read yet, and waits on that reading. A name used twice in one declared path must be the
        same text both times."""
        placed = self._graph_files()
        if placed is None:
            return [file for file in searched[declared.glob] if self._names(label, declared, file)]
        kept = [file for file in searched[declared.glob] if not self._listed_elsewhere(placed, file) and not placed.holds_none_of(file)]
        here = self._fidelity.files
        named = {file for file in [*kept, *here] if self._names(label, declared, file)}
        by_content = {file for file in here if self._by_content and markdown_format.Format.from_extension(file.suffix) == markdown_format.Format(label)}
        return sorted(named | by_content, key=lambda file: file.as_posix())

    def _listed_elsewhere(self, placed: PracticeFiles, file: Path) -> bool:
        """Whether the graph placed file at another fidelity of this practice, one whose declared outputs list it, or,
        for a practice whose files are placed by what they hold, one that writes the file's format."""
        fidelity = placed.fidelity_of(file)
        if not fidelity or fidelity == self._fidelity.name:
            return False
        other = self._output.practice.guidance.fidelities.entries.get(fidelity)
        if other is None:
            return False
        written_there = self._by_content and markdown_format.Format.from_extension(file.suffix) in {markdown_format.Format(label) for label in other.outputs}
        return written_there or other.declared.includes(self._session.repo.path_from_top(file))

    def _placed_here_by_content(self, placed: PracticeFiles | None, file: Path) -> bool:
        """Whether the graph placed file at this fidelity, for a practice whose files are placed by what they hold."""
        return placed is not None and self._by_content and placed.fidelity_of(file) == self._fidelity.name

    @property
    def _by_content(self) -> bool:
        """Whether a file the graph placed at a fidelity of this fidelity's practice is that fidelity's whatever the paths
        it declares call it (``PracticeReading.places_files_by_content``)."""
        practice = self._fidelity.practice_guidance
        return practice is not None and practice.reading.places_files_by_content

    def _names(self, label: str, declared: DeclaredFile, file: Path) -> bool:
        """Whether the declared pattern, of the format label, names file."""
        return self._fidelity.declared.includes(file.as_posix(), label) or bool(declared.pattern.search(file.as_posix()))

    def _graph_files(self) -> PracticeFiles | None:
        """The files the session's knowledge graph placed at each fidelity of this fidelity's practice
        (``practice.files``), the graph made first when no call has made it yet; none for a fidelity of no practice, or
        of one the graph does not hold."""
        practice = self._held_practice()
        return practice.files if practice is not None else None

    def _held_practice(self) -> PracticeGuidance | None:
        """This fidelity's practice, the session's graph made first when no call has made it yet; none for a fidelity of
        no practice, or of one the graph does not hold."""
        practice = self._fidelity.practice_guidance
        if practice is None or practice.key not in self._session.session_graph.graph.practices.held:
            return None
        return practice

    def _exists(self, declared: DeclaredFile) -> bool:
        """Whether the file the declared path names outright is in the repository."""
        return (self._session.repo.root / declared.glob).exists()

    def _output_names(self, declared: str | list[str], chosen_name: str | None) -> list[str]:
        """The file names a declared output writes: the chosen name in place of the declared one for a single-file
        output."""
        names = [declared] if isinstance(declared, str) else list(declared)
        is_single_file = len(names) == 1 and not set(names[0]) & _OUTPUT_PATTERN_MARKS
        return [PurePosixPath(names[0]).with_name(chosen_name).as_posix()] if chosen_name and is_single_file else names

    def _is_production_code(self, file: str) -> bool:
        """Whether file is production code rather than a test of it, as its practice tells them apart."""
        practice = self._fidelity.practice_guidance
        return practice is None or practice.is_production_code(file)

    def _under_root(self, name: str, root: Path) -> str:
        """A declared name under root, this fidelity's root, where its practice places it (``placed_under``); empty
        when it lands nowhere under root. A declared folder keeps its closing slash."""
        folder_mark = "/" if name.endswith("/") else ""
        practice = self._fidelity.practice_guidance
        declared = PurePosixPath(name)
        placed = practice.placed_under(declared, root) if practice is not None else root / declared
        return f"{placed.as_posix()}{folder_mark}" if placed is not None else ""

    def documents(self) -> list[dict[str, Path]]:
        """Each document of the fidelity as the file every format alignment compares writes it to, by format, the
        leading format first: the files the fidelity declares beside one another (``saved_beside``), found from each
        file that is there. A document with a file of one format alone is left out, as is every document while fewer
        than two such formats are chosen."""
        formats = self._output.compared_formats
        if len(formats) < 2:
            return []
        leading, listed = formats[0], self.files()
        there = [(name, self._session.paths.path_named(entry.path)) for name in formats for entry in listed.get(name, []) if entry.exists]
        leads = [file if name == leading else self._beside(file, leading) for name, file in there]
        documents = {lead: {leading: lead, **self._others_beside(lead, formats[1:])} for lead in dict.fromkeys(leads) if lead is not None}
        return [files for files in documents.values() if len(files) > 1]

    def _others_beside(self, lead: Path, formats: list[str]) -> dict[str, Path]:
        placed = ((name, self._beside(lead, name)) for name in formats)
        return {name: file for name, file in placed if file is not None}

    def _beside(self, file: Path, format: str) -> Path | None:
        """The file the fidelity writes format to for the document file is of, as a render of file places it: where
        the fidelity declares it, else beside file under the name the fidelity writes format to; none when it names
        none."""
        named = self._fidelity.declared.file_name_beside(file.as_posix(), format)
        return self.saved_beside(file, format) or (file.parent / named if named else None)


# Whether paths on this system name one file whatever their case, as Windows' do: pathlib compares them so.
_CASE_FOLDED = os.path.normcase("Aa") != "Aa"


class _PathText:
    """A path as text compared the way pathlib compares paths, folded to lower case where case names no other file,
    so whether one folder holds a file is read off the text: a page asks it of thousands of files for every fidelity,
    and walking a path's parents makes a path for each of them."""

    def __init__(self, path: Path) -> None:
        text = str(path)
        self.text = text.lower() if _CASE_FOLDED else text
        self._as_folder = self.text if self.text.endswith(os.sep) else f"{self.text}{os.sep}"

    def holds(self, other: _PathText) -> bool:
        """Whether this folder is one of other's parents: other lies under it and is not it."""
        return other.text != self.text and other.text.startswith(self._as_folder)


def latest_version(file: Path) -> Path:
    """The latest version of file kept beside it, ``story-map.version-2.whiteboard`` for ``story-map.whiteboard``: a
    board regenerated after people edited it is published as a new version, so a page opens the newest; file itself
    when no version is kept."""
    numbered = {}
    for sibling in file.parent.glob(f"{file.stem}.version-*{file.suffix}") if file.parent.is_dir() else []:
        number = sibling.name[len(file.stem) + len(".version-"): -len(file.suffix) or None]
        if number.isdigit():
            numbered[int(number)] = sibling
    return numbered[max(numbered)] if numbered else file


def publication_of(file: Path) -> Publication:
    """Where a file is published, which a page opens instead of the file: a ``.whiteboard`` file on the board in Claude
    the file keeps in its own ``board`` field, and a design canvas version's ``canvas.json``
    (``<design-canvas>/version-N/project/canvas.json``) at the link its versions record (``versions.json``), under the
    title it is published with (``ux-mockup``, or ``ux-mockup.version-N`` while versions are kept); nowhere for any
    other file. A whiteboard or a canvas not yet published is still named as one, with no link."""
    if file.suffix == Whiteboard.SUFFIX:
        return Publication(Whiteboard.board_of(file), WHITEBOARD_KIND)
    if file.name != "canvas.json" or file.parent.name != "project":
        return Publication()
    version = file.parent.parent
    versions = CanvasVersions(version.parent)
    return Publication(versions.published.of(version.name) or "", DESIGN_CANVAS_KIND, versions.version_named(version.name).title)


def _once_each(entries: Iterable[FileEntry]) -> list[FileEntry]:
    """entries with each file once, where it is first listed: two patterns a fidelity declares for one format, such as a
    story test below a sub-epic and below an epic, can both find one file, and a page shows each file as one tab."""
    kept: dict[str, FileEntry] = {}
    for entry in entries:
        kept.setdefault(entry.path, entry)
    return list(kept.values())

