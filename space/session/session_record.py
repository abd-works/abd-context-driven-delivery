"""SessionRecord - one session's ``session.json``: its typed fields, and each change to it saved on main."""

from __future__ import annotations

import copy
import fnmatch
import os
from contextlib import ExitStack, contextmanager
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Generic, Iterator, TypeVar

from harness.installation.json_file import LEFT_BESIDE, HeldJsonFile, JsonFile
from harness.process.answer_reads import ANSWER_READS, HeldForAnswer
from harness.process.file_swap import FileSwap
from harness.git.git_facts import local_branch_name

if TYPE_CHECKING:
    from space.session.session import Session

SESSION_FILE = "session.json"
# How much of a saved value a save's commit message shows: a workpath or a list can be long.
_SHOWN_CHARACTERS = 40
# Keys an older session.json holds that no reader needs any more: what a practice chose was kept apart from whether it
# was on (``outputs``), and the checkout's folder was written and never read (``repo_path``). Both go on the next save.
_RETIRED_KEYS = ("outputs", "repo_path")
_PRACTICES = "practices"
_FIDELITIES = "fidelities"
# The folder a practice and the folders a fidelity wrote under, which older files kept and a session no longer chooses:
# the repository's .context/config.json names where each practice writes.
_ROOT = "root"
_ROOTS = "roots"
# The format a Claude Whiteboard board and a Claude Design canvas are both drawn in, and the formats and the group an
# older file chose them by (CDR 0006).
_CLAUDE_ARTIFACT = "claude_artifact"
_CANVAS_GROUP = "canvas"
_WHITEBOARD = "whiteboard"
_REPLACED_BY_CLAUDE_ARTIFACT = frozenset({_WHITEBOARD, "claude_design", _CANVAS_GROUP})
# The fidelities, by practice, whose Claude artifact is the design canvas: a whiteboard an older file chose there names a
# board the fidelity no longer draws, so it is left out rather than read as the design canvas (card 49ff5963d921).
_DESIGN_CANVAS_FIDELITIES = frozenset({("ux", "mockup")})
_DIAGRAM_GROUP = "diagram"
_GUIDANCE = "guidance"
_TEST_TIERS = "test_tiers"
_FILTER = "filter"
# The tiers a module's tests can use: unit for every module, server for one that publishes operations through a server,
# web for one that shows a page.
TEST_TIERS = ("unit", "server", "web")

# What a change to session.json leaves beside it, as every JSON file's writes do (``LEFT_BESIDE``), which no save
# commits: the lock file a change holds it by, and the text a writer staged and was killed before it swapped it in.
_LEFT_BESIDE = tuple(f"{SESSION_FILE}{pattern}" for pattern in LEFT_BESIDE)

Value = TypeVar("Value")


class _Field(Generic[Value]):
    """One top-level field of session.json, read with its default when the file does not hold it."""

    def __init__(self, key: str, default: Value) -> None:
        self.key = key
        self._default = default

    def __get__(self, fields: SessionFields | None, owner: type) -> Value:
        if fields is None:
            return self  # type: ignore[return-value]
        found = fields.raw.get(self.key)
        return self._default if found is None else found

    def __set__(self, fields: SessionFields, value: Value) -> None:
        fields.raw[self.key] = value


class _BranchField(_Field[str]):
    """The branch a checkout recorded, read by its short name, as git lists branches: a record holding the full ref,
    such as refs/heads/claude/alpha-cef4bc, names the same branch as claude/alpha-cef4bc."""

    def __get__(self, fields: SessionFields | None, owner: type) -> str:
        if fields is None:
            return self  # type: ignore[return-value]
        return local_branch_name(str(super().__get__(fields, owner) or ""))


class FidelityFields:
    """What session.json keeps for one fidelity of a practice: the formats chosen for it (none before
    anyone chose), the file name chosen for each format of a single-file output, and the master its formats were last
    drawn from."""

    def __init__(self, raw: dict) -> None:
        self._raw = raw

    @property
    def formats(self) -> list[str] | None:
        chosen = self._raw.get("formats")
        return None if chosen is None else list(chosen)

    @formats.setter
    def formats(self, chosen: list[str]) -> None:
        self._raw["formats"] = list(chosen)

    @property
    def file_names(self) -> dict[str, str]:
        return dict(self._raw.get("file_names", {}))

    @property
    def drawn_from(self) -> str:
        """The format group, by its label, that was the master when the fidelity's formats were last drawn from it; none
        before any was kept."""
        return str(self._raw.get("drawn_from") or "")

    @drawn_from.setter
    def drawn_from(self, label: str) -> None:
        self._raw["drawn_from"] = label


class PracticeFields:
    """What session.json keeps for one practice: whether the session works on it, and what it keeps for each of its
    fidelities."""

    def __init__(self, raw: dict) -> None:
        self._raw = raw

    @property
    def enabled(self) -> bool:
        return bool(self._raw.get("enabled", True))

    @enabled.setter
    def enabled(self, is_enabled: bool) -> None:
        self._raw["enabled"] = is_enabled

    def fidelity(self, name: str) -> FidelityFields:
        """What the practice keeps for its fidelity called name, kept from now on once it is changed."""
        return FidelityFields(self._raw.setdefault(_FIDELITIES, {}).setdefault(name, {}))


class SelectionFields:
    """The session's guidance selection as session.json keeps it: the stages selected (none before anyone chose), each
    format chip as last pressed, the master format, which files the pages show, and the version every change raises."""

    def __init__(self, raw: dict) -> None:
        self._raw = raw

    @property
    def stages(self) -> list[str] | None:
        chosen = self._raw.get("stages")
        return None if chosen is None else list(chosen)

    @stages.setter
    def stages(self, chosen: list[str]) -> None:
        self._raw["stages"] = list(chosen)

    @property
    def chips(self) -> dict[str, bool]:
        """Each format chip pressed on the chat bar, by its group's label, on or off as last pressed: a chip never
        pressed reads from the formats its fidelities keep."""
        return {str(label): bool(is_on) for label, is_on in (self._raw.get("chips") or {}).items()}

    @chips.setter
    def chips(self, pressed: dict[str, bool]) -> None:
        self._raw["chips"] = dict(pressed)

    @property
    def master_format(self) -> str:
        """The format group a person made the master, by its label, such as code; none before anyone made one."""
        return str(self._raw.get("master_format") or "")

    @master_format.setter
    def master_format(self, label: str) -> None:
        self._raw["master_format"] = label

    @property
    def leading_told(self) -> list[str]:
        """The stage:group pairs, such as `Discovery:diagram`, the person was told format alignment draws from rather than
        the markdown; none before an alignment told any."""
        return [str(pair) for pair in self._raw.get("leading_told") or []]

    @leading_told.setter
    def leading_told(self, pairs: list[str]) -> None:
        self._raw["leading_told"] = list(pairs)

    @property
    def files_shown(self) -> str:
        """Which files every pane shows, as last chosen; none before anyone chose."""
        return str(self._raw.get("files_shown") or "")

    @files_shown.setter
    def files_shown(self, chosen: str) -> None:
        self._raw["files_shown"] = chosen

    @property
    def rules_on(self) -> list[str]:
        """The collections of rules every pane shows, by key, such as `stories/story_map`: none before anyone chose."""
        return [str(key) for key in self._raw.get("rules_on") or []]

    @rules_on.setter
    def rules_on(self, keys: list[str]) -> None:
        self._raw["rules_on"] = list(keys)

    @property
    def rules_off(self) -> list[str]:
        """The rules turned off alone, by key, such as `stories/story_map/verb-noun-format`."""
        return [str(key) for key in self._raw.get("rules_off") or []]

    @rules_off.setter
    def rules_off(self, keys: list[str]) -> None:
        self._raw["rules_off"] = list(keys)

    @property
    def cross_file(self) -> bool:
        """Whether every pane shows the rules only the whole working copy finds."""
        return bool(self._raw.get("cross_file", False))

    @cross_file.setter
    def cross_file(self, is_on: bool) -> None:
        self._raw["cross_file"] = is_on

    @property
    def version(self) -> int:
        return int(self._raw.get("version", 0))

    @version.setter
    def version(self, number: int) -> None:
        self._raw["version"] = number

    @property
    def rules_counted(self) -> bool:
        """Whether the session counts and shows violations of rules at all: yes until the person turns Rules off."""
        return bool(self._raw.get("rules_counted", True))

    @rules_counted.setter
    def rules_counted(self, is_on: bool) -> None:
        self._raw["rules_counted"] = is_on


class SessionFields:
    """What one session.json holds, each field typed: the session's name, title, scope, workpath, tags, overlays, parent
    and whether it was pulled out of it, the branch, worktree and chat its checkout recorded, its guidance selection, its
    filter, and what it keeps for each practice. A file in an older shape is upgraded as it is read; what other owners keep there,
    such as the board's stage, is kept as it is and changed only through their own part (``SessionRecord.extra``)."""

    KEYS = frozenset({"name", "title", "scope", "workpath", "tags", "overlays", "parent", "pulled_out", "branch", "worktree", "chat", "guidance", _PRACTICES, _TEST_TIERS, _FILTER})

    name = _Field("name", "")
    title = _Field("title", "")
    scope = _Field("scope", "")
    workpath = _Field("workpath", "")
    tags = _Field[list]("tags", [])
    overlays = _Field[list]("overlays", [])
    parent = _Field("parent", "")
    pulled_out = _Field("pulled_out", False)
    branch = _BranchField("branch", "")
    worktree = _Field("worktree", "")
    chat = _Field("chat", "")
    # The three areas the session narrows its graph to, each the node paths it holds by practice (*SessionFilter*).
    filter = _Field[dict](_FILTER, {})

    def __init__(self, raw: dict) -> None:
        # What upgrading an older file left out, each said as the session log says it; none for a file in today's shape.
        self.left_out: list[str] = []
        self.raw = _upgraded(raw, self.left_out)

    @property
    def guidance(self) -> SelectionFields:
        return SelectionFields(self.raw.setdefault("guidance", {}))

    def practice(self, key: str) -> PracticeFields:
        """What session.json keeps for the practice whose key is key; nothing saved yet reads as the defaults."""
        return PracticeFields(self.raw.setdefault(_PRACTICES, {}).setdefault(key, {}))

    @property
    def test_tiers(self) -> dict[str, dict[str, str]]:
        """The test tiers each module uses, by the module's path from the project, each tier with its test tool; none
        before a generate or a render recorded any. A record in another shape is refused with MisshapenTestTiersError,
        never read as no tiers chosen, which would let a story of an app pass with no server or web test."""
        held = self.raw.get(_TEST_TIERS)
        if held is None:
            return {}
        if not isinstance(held, dict):
            raise MisshapenTestTiersError(held)
        return {module: self._tiers_of(module, tiers) for module, tiers in held.items()}

    @test_tiers.setter
    def test_tiers(self, recorded: dict[str, dict[str, str]]) -> None:
        self.raw[_TEST_TIERS] = {module: dict(tiers) for module, tiers in recorded.items()}

    def _tiers_of(self, module: str, tiers: object) -> dict[str, str]:
        if not isinstance(tiers, dict):
            raise MisshapenTestTiersError({module: tiers})
        misshapen = {tier: tool for tier, tool in tiers.items() if tier not in TEST_TIERS or not isinstance(tool, str) or not tool}
        if misshapen:
            raise MisshapenTestTiersError({module: misshapen})
        return dict(tiers)

    def as_dict(self) -> dict:
        """The fields as session.json writes them, empty parts left out."""
        written = {key: value for key, value in self.raw.items() if key not in _RETIRED_KEYS}
        if not written.get("guidance"):
            written.pop("guidance", None)
        for key in (_TEST_TIERS, _FILTER):
            if key in written and not written[key]:
                written.pop(key)
        practices = {key: _kept(practice) for key, practice in dict(written.get(_PRACTICES) or {}).items()}
        practices = {key: practice for key, practice in practices.items() if practice}
        if practices:
            written[_PRACTICES] = practices
        else:
            written.pop(_PRACTICES, None)
        return written


def _kept(practice: dict) -> dict:
    """A practice's entry with no empty fidelity left in it, as a read that asked for one before it was saved leaves."""
    fidelities = {name: fidelity for name, fidelity in dict(practice.get(_FIDELITIES) or {}).items() if fidelity}
    kept = {key: value for key, value in practice.items() if key != _FIDELITIES}
    return {**kept, _FIDELITIES: fidelities} if fidelities else kept


def _upgraded(raw: dict, left_out: list[str]) -> dict:
    """raw in today's shape: each fidelity's file names, kept apart under ``outputs`` by older files, with the roots
    older files kept left out, and its formats, kept under the practice's ``formats``, are merged into one entry per
    fidelity under the practice; the whiteboard, the design canvas and the canvas group a fidelity chose are its Claude
    artifact (CDR 0006), but a whiteboard chosen where the Claude artifact is the design canvas is left out, said in
    left_out. A file already in today's shape is answered as it is."""
    held = dict(raw)
    practices = {key: dict(value) for key, value in dict(held.get(_PRACTICES) or {}).items()}
    outputs = dict(held.pop("outputs", None) or {})
    for key, practice in practices.items():
        _merge_formats(practice)
        _claude_artifacts_chosen(key, practice, left_out)
    for key, chosen in outputs.items():
        _merge_outputs(practices.setdefault(key, {}), dict(chosen))
    for practice in practices.values():
        _roots_left_out(practice)
    if practices:
        held[_PRACTICES] = practices
    held.pop("repo_path", None)
    _canvas_chip_moved(held)
    return held


def _canvas_chip_moved(held: dict) -> None:
    """Take the canvas group's chip an older file kept among the format groups pressed into the diagram group's: the
    canvas group went, its design canvas drawn as a Claude artifact in the diagram group (CDR 0006), so a canvas chip
    pressed presses the diagram chip, and one not pressed leaves it as it was."""
    selection = held.get(_GUIDANCE)
    chips = selection.get("chips") if isinstance(selection, dict) else None
    if not isinstance(chips, dict) or _CANVAS_GROUP not in chips:
        return
    moved = {label: pressed for label, pressed in chips.items() if label != _CANVAS_GROUP}
    if chips[_CANVAS_GROUP]:
        moved[_DIAGRAM_GROUP] = True
    held[_GUIDANCE] = {**selection, "chips": moved}


def _merge_formats(practice: dict) -> None:
    """Move the formats an older file kept under the practice's ``formats`` onto each fidelity's entry."""
    for name, chosen in dict(practice.pop("formats", None) or {}).items():
        _fidelity_of(practice, name)["formats"] = [chosen] if isinstance(chosen, str) else list(chosen)


def _claude_artifacts_chosen(key: str, practice: dict, left_out: list[str]) -> None:
    """Read each fidelity's chosen whiteboard, design canvas and canvas group, the formats an older file kept before a
    Claude Whiteboard board and a Claude Design canvas were one format, as its one Claude artifact, in the place the
    first held; a whiteboard chosen at a fidelity whose Claude artifact is the design canvas is left out, said in
    left_out, since reading it as the Claude artifact would switch the design canvas on for a session that chose a
    board."""
    for name, fidelity in dict(practice.get(_FIDELITIES) or {}).items():
        chosen = fidelity.get("formats") if isinstance(fidelity, dict) else None
        if not chosen or not _REPLACED_BY_CLAUDE_ARTIFACT.intersection(chosen):
            continue
        if (key, name) in _DESIGN_CANVAS_FIDELITIES and _WHITEBOARD in chosen:
            chosen = [format for format in chosen if format != _WHITEBOARD]
            left_out.append(f"the whiteboard chosen for {key} {name}: its Claude artifact is the design canvas, which draws no board")
        renamed = [_CLAUDE_ARTIFACT if format in _REPLACED_BY_CLAUDE_ARTIFACT else format for format in chosen]
        practice[_FIDELITIES] = {**practice[_FIDELITIES], name: {**fidelity, "formats": list(dict.fromkeys(renamed))}}


def _merge_outputs(practice: dict, chosen: dict) -> None:
    """Move each fidelity's file names an older file kept under ``outputs`` onto the practice's fidelities; the roots
    it kept there are left out, since the repository's ``.context/config.json`` names where each practice writes."""
    for name, value in chosen.items():
        if name != _ROOT:
            _merge_fidelity_output(_fidelity_of(practice, name), dict(value))


def _merge_fidelity_output(fidelity: dict, output: dict) -> None:
    """One fidelity's file names by part, as an older file kept them beside its ``root`` or ``roots``."""
    for part, kept in output.items():
        if part not in (_ROOT, _ROOTS):
            fidelity.setdefault("file_names", {})[part] = kept


def _roots_left_out(practice: dict) -> None:
    """Take out the root an older file kept for the practice and the roots it kept for each fidelity: the repository's
    ``.context/config.json`` names where each practice writes, and a session chooses none."""
    practice.pop(_ROOT, None)
    for fidelity in dict(practice.get(_FIDELITIES) or {}).values():
        if isinstance(fidelity, dict):
            fidelity.pop(_ROOTS, None)


def _fidelity_of(practice: dict, name: str) -> dict:
    return practice.setdefault(_FIDELITIES, {}).setdefault(name, {})


class OwnedFields:
    """The fields one owner outside the session keeps in its session.json, such as the board's stage and mark for a
    ticket: read and changed by that owner alone, never one of the session's own fields."""

    def __init__(self, record: SessionRecord, owner: str) -> None:
        self._record = record
        self._owner = owner

    def get(self, key: str) -> object:
        return self._record.fields.raw.get(self._owned(key))

    def save(self, **values: object) -> None:
        """Keep values under their keys, committed on main."""
        self.save_beside(None, **values)

    def save_beside(self, change: Callable[[SessionFields], object] | None, **values: object) -> None:
        """Keep values under their keys in the one write of session.json that also makes change, one of the session's
        own changes such as a child leaving its parent's card as the board places it, so both are written or neither;
        none makes no change beside them. Committed on main."""
        RecordChanges([self.change_beside(change, values)]).write()

    def _owned(self, key: str) -> str:
        if key in SessionFields.KEYS:
            raise SessionFieldOwnedError(self._owner, key)
        return key

    def change_beside(self, change: Callable[[SessionFields], object] | None, values: dict[str, object]) -> RecordChange:
        """The change ``save_beside`` writes, not written yet, so it can be written with the changes of other
        session.json files as one (*RecordChanges*); a key that is one of the session's own fields is refused now."""
        for key in values:
            self._owned(key)

        def both(fields: SessionFields) -> None:
            if change is not None:
                change(fields)
            fields.raw.update(values)

        return self._record.change(both, ", ".join(f"{key} {value}" for key, value in values.items()))


class RecordChange:
    """One change of one session.json, made with others as one write (*RecordChanges*): the file held, read and changed before any of them is written, and put back as it was when a later one cannot be written."""

    def __init__(self, record: SessionRecord, file: JsonFile, change: Callable[[SessionFields], object], said: str) -> None:
        self._record = record
        self._file = file
        self._change = change
        self._said = said
        # The file as it was before the change, its bytes as they were, so a put back leaves it as a person wrote it;
        # none when there was no file. Read while the file is held.
        self._before: bytes | None = None
        # The fields as the change left them; none until it is made.
        self._fields: SessionFields | None = None

    @property
    def path(self) -> Path:
        return self._file.path

    @contextmanager
    def held(self) -> Iterator[None]:
        """Hold the file from the change's read to its write (*JsonFile.held*)."""
        with self._file.held():
            yield

    def made(self) -> None:
        """Read the file as it is now, past what an earlier read kept, and make the change on what it holds: one that
        cannot be read is refused by name (*JsonFileUnreadable*), and nothing is written."""
        fields = SessionFields(self._file.read())
        self._before = FileSwap(self.path).read_bytes() if self._file.exists() else None
        self._change(fields)
        self._fields = fields

    def written(self) -> None:
        self._file.write(self._fields.as_dict())

    def put_back(self) -> None:
        """Leave the file as it was before the change, byte for byte, or gone when there was none."""
        if self._before is None:
            self.path.unlink(missing_ok=True)
            return
        FileSwap(self.path).write_bytes(self._before)

    def ended(self) -> None:
        """Have the record read its file again on the next ask, whether the change was written or not."""
        self._record.read_again()

    def saved(self) -> None:
        """Say in the session log what upgrading the file left out, and queue its save on main."""
        self._record.changed(self._fields, self._said)


class RecordChanges:
    """Changes of several session.json files written as one, as a parent dragged with its children asks: each file held, read and changed before any is written, so a file that is busy, unreadable or refuses the change refuses them all; a write that fails puts back each file written before it, every one tried, and a file that cannot be put back is named beside the write's own failure, never in its place."""

    def __init__(self, changes: list[RecordChange]) -> None:
        self._changes = changes

    def write(self) -> None:
        """Hold every file, in the order of their paths as the file system compares them, so two writers of the same
        files never wait on each other, whatever capitals each names a path in on Windows; make every change, then write
        each; a write that fails puts back the files written before it and is raised. Each
        record reads its file again afterwards, and only once all are written is each saved on main. It begins a new
        answer, so no read in this process answers what the files held before."""
        try:
            with ExitStack() as holds:
                for change in sorted(self._changes, key=lambda change: os.path.normcase(change.path)):
                    holds.enter_context(change.held())
                for change in self._changes:
                    change.made()
                self._written_or_put_back()
        finally:
            for change in self._changes:
                change.ended()
            ANSWER_READS.begin()
        for change in self._changes:
            change.saved()

    def _written_or_put_back(self) -> None:
        written: list[RecordChange] = []
        try:
            for change in self._changes:
                change.written()
                written.append(change)
        except BaseException as unwritten:
            for change in reversed(written):
                try:
                    change.put_back()
                except OSError as stuck:
                    unwritten.add_note(f"{change.path} was not put back: {stuck}")
            raise


class SessionFieldOwnedError(ValueError):
    """An owner outside the session tried to change one of the session's own fields, which only the session's part
    that owns it writes."""

    def __init__(self, owner: str, key: str) -> None:
        super().__init__(f"{owner} cannot change {key}: it is the session's own field")
        self.owner = owner
        self.key = key


class SessionRecordMissingError(LookupError):
    """A session found on the board has no session.json to read any more, such as one moved or removed since it was
    found, so a change that checks it before writing refuses rather than write a new file holding only its own fields."""

    def __init__(self, session: str, path: Path | None) -> None:
        super().__init__(f"session {session} has no session.json to read at {path}" if path is not None else f"session {session} has no folder holding its session.json")
        self.session = session
        self.path = path


class MisshapenTestTiersError(ValueError):
    """A session.json keeps its test tiers in a shape that cannot be read: anything other than, for each module, a test
    tool for each of the tiers unit, server and web it uses."""

    def __init__(self, found: object) -> None:
        super().__init__(
            f"session.json keeps {_TEST_TIERS} as {found!r}: it holds, for each module's path, the test tool of each "
            f'tier the module uses ({", ".join(TEST_TIERS)}), such as {{"space/kanban": {{"unit": "mamba"}}}}'
        )
        self.found = found


class SessionRecord:
    """The ``session.json`` in one session's folder, which holds its typed fields (*SessionFields*). It is read once for
    each answer that asks (*AnswerReads*), and between answers again only once the file changes. Every change a session
    makes to its folder is queued to be saved on main through it, so its caller never waits for git. Each part of the
    session changes its own fields through ``update``; an owner outside the session keeps its own through ``extra``."""

    def __init__(self, session: Session) -> None:
        self._session = session
        # Its session.json, read again only once the file changes; none before the session has a folder.
        self._held: HeldJsonFile | None = None
        # The file itself, which a change holds, reads and writes; none before the session has a folder.
        self._kept: JsonFile | None = None
        # What its session.json holds, read into its typed fields once for each answer that asks.
        self._fields = HeldForAnswer[SessionFields]()

    def kept_in(self, folder: Path | None) -> None:
        """Read the session.json of folder from now on, the session's folder since it was given one or moved."""
        self._kept = JsonFile(folder / SESSION_FILE) if folder is not None else None
        self._held = HeldJsonFile(self._kept) if self._kept is not None else None
        self._fields.drop()

    @property
    def fields(self) -> SessionFields:
        """What ``session.json`` holds, read once for each answer that asks; nothing before the session has a folder."""
        held = self._held
        if held is None:
            return SessionFields({})
        return self._fields.get(self._session.answer, lambda: self._upgrade_kept(SessionFields(held.read())))

    def _upgrade_kept(self, fields: SessionFields) -> SessionFields:
        """fields, read from session.json; when upgrading an older file left something out, the upgrade is written to
        the file, saved on main and said in the session log, once: the next read finds nothing left to leave out."""
        if not fields.left_out:
            return fields
        with self.held():
            self._file.write(SessionFields(self._file.read()).as_dict())
        self._left_out_said(fields)
        self.saved("formats upgraded")
        return fields

    def _left_out_said(self, fields: SessionFields) -> None:
        """Say in the session log each thing upgrading an older session.json left out, once the upgrade is written."""
        for said in fields.left_out:
            self._session.log.by(None).note(f"session.json upgraded: left out {said}")

    @property
    def fields_on_disk(self) -> SessionFields:
        """What ``session.json`` holds now, read past this answer's reads: another call changes it."""
        return SessionFields(self._held.read() if self._held is not None else {})

    def refuse_unreadable(self) -> None:
        """Read ``session.json`` as it is now, past this answer's reads, and refuse by name one that cannot be read
        (*JsonFileUnreadable*), such as one a killed writer left half written, or one that is not there to read
        (*SessionRecordMissingError*), such as one moved or removed since the session was found, so a change of several
        sessions checks each before it writes any. Main has no session.json until something is saved in it, so it reads
        as empty and passes."""
        kept = self._kept
        if kept is None or not kept.exists():
            if self._session.is_main:
                return
            raise SessionRecordMissingError(self._session.name, kept.path if kept is not None else None)
        kept.read()

    def read_again(self) -> None:
        """Forget what was read, in this answer and between answers, so the next ask reads the file."""
        self._fields.drop()
        if self._kept is not None:
            self._held = HeldJsonFile(self._kept)

    def extra(self, owner: str) -> OwnedFields:
        """The fields owner, a module outside the session such as the board's ticket, keeps in this session.json."""
        return OwnedFields(self, owner)

    def update(self, change: Callable[[SessionFields], object], said: str) -> None:
        """Change the fields as ``session.json`` holds them now, not as this answer read them, keeping what others store
        there, and make the session's folder when it has none yet, as a project's main session has none until something
        is saved in it. said names the change in the commit that saves it on main. It begins a new answer, so no read in
        this process answers what the file held before. The file is held from the read to the write (``held``), so a
        change another chat or process makes to the same session at the same moment waits its turn and neither is lost.
        A session.json that is not a readable JSON object, such as one a killed writer left half written, is refused by
        name (*JsonFileUnreadable*) and left as it is, never read as empty and written over."""
        RecordChanges([self.change(change, said)]).write()

    @contextmanager
    def held(self) -> Iterator[None]:
        """Hold ``session.json`` for one change, from its read to its write (``JsonFile.held``, the operating system's
        lock on ``session.json.lock`` beside it). Every change to the record goes through ``update``, which holds it,
        so no caller changes it unheld. The lock ends when its holder lets go or its process ends, however it ends, so
        a killed holder blocks nobody; a holder that keeps it past the wait refuses the waiting change (*JsonFileBusy*)."""
        with self._file.held():
            yield

    def is_its_file(self, path: Path) -> bool:
        """Whether path is this record's session.json, however it is spelt: compared once both are resolved, and
        without regard to case where the file system has none, so no spelling of the path reaches the file past the
        held change."""
        return os.path.normcase(str(Path(path).resolve())) == os.path.normcase(str(self._file.path.resolve()))

    def is_left_beside(self, path: Path) -> bool:
        """Whether path is a file a change to a session.json leaves beside it: the lock file a change holds it by, or
        the text a writer staged and was killed before it swapped it in. Neither is a file of the session's work."""
        return any(fnmatch.fnmatchcase(Path(path).name, pattern) for pattern in _LEFT_BESIDE)

    @property
    def _file(self) -> JsonFile:
        """Its session.json: in the folder it was given, else where the session's file will be once something is saved."""
        return self._kept if self._kept is not None else JsonFile(self._session.session_file)

    def save(self) -> None:
        """Save the session's name and workpath, creating its folder, and keep the fields others store there, such as a
        board ticket's title, scope, and parent."""
        session = self._session
        if session.record_folder is None:
            return
        name, workpath = session.name, session.workpath_from_checkout

        def placed(fields: SessionFields) -> None:
            fields.name = name
            fields.workpath = workpath

        self.update(placed, f"name {name}, workpath {workpath}")

    def saved(self, change: str) -> None:
        """Queue the save on main of change to the session, such as ``stage Specification``: every change to a session
        is kept on main for every chat and worktree, committed and pushed on the saving thread."""
        self._session.sessions.saves.later(f"sessions: {self._session.name} {change}")

    def _shown(self, text: str) -> str:
        """A saved value as a commit message names it, cut short."""
        return text if len(text) <= _SHOWN_CHARACTERS * 3 else f"{text[:_SHOWN_CHARACTERS * 3]}…"

    def change(self, change: Callable[[SessionFields], object], said: str) -> RecordChange:
        """change, not made yet, of the fields as ``session.json`` will hold them once it is held: written alone by
        ``update``, or with the changes of other sessions' files as one (*RecordChanges*). said names it in the commit."""
        return RecordChange(self, self._file, change, said)

    def changed(self, fields: SessionFields, said: str) -> None:
        """After fields were written: say in the session log what upgrading the file left out, and queue the save of
        the change said names on main."""
        self._left_out_said(fields)
        self.saved(self._shown(said))
