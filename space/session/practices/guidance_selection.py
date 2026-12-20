"""Guidance selection — the stages, practices, and formats a session's work shows and acts on.

The chat bar's stage buttons, practice dots, and format chips, and the Files app's toggles, are all one selection the
session holds (``session.guidance``): which stages are selected, which practices the session works on, and which formats
are chosen for the fidelities those cover. A press changes it through ``Session.toggle_guidance``; every change raises
its version once, so a page waiting on ``Session.guidance_selection_after`` hears it at once. It writes the command an
action runs on its fidelities, the one place a command and its ``format=`` are written.
"""
from __future__ import annotations

import functools
from typing import TYPE_CHECKING, Callable, ClassVar, Iterable, Literal

from harness.agent_tools.news_wait import NEWS_WAITS, News, NewsWait
from harness.agent_tools.progress import report_progress
from harness.graph.change_log import FidelityFormat, FormatState
from harness.graph.pattern_overlays import GraphOverlay
from harness.graph.schema_edges import SchemaKey
from harness.graph.schema_rules import SchemaOverlays
from harness.graph.violation import Violation
from harness.guidance.action_catalogue import ACTION_CATALOGUE
from harness.guidance.rule import HeldViolation, RulesCollection
from harness.guidance.stages import DISCOVERY, HARDENING, IMPLEMENTATION, SPECIFICATION, STAGES
from harness.installation.data_class import data_field
from harness.markdown.format import Format
from harness.process.answer_reads import HeldForAnswer
from space.session.practices.file_listing import FileListing

if TYPE_CHECKING:
    from harness.agent_tools.tool_call import ToolCall
    from harness.guidance.guidance import FidelityGuidance
    from space.session.files.session_files import UncommittedFiles
    from space.session.practices.practice_session_output import PracticeSessionOutput
    from space.session.session import Session

# How long a page's waiting read of the guidance selection waits for a change before answering it unchanged, and how
# often it looks for a change another process wrote.
GUIDANCE_WAIT_SECONDS = 25
GUIDANCE_CHECK_SECONDS = 1.0
# Wakes every waiting read of a guidance selection this server changed, so none of them checks the disk in a loop.
_GUIDANCE_CHANGED = News()

# The part of the selection a press toggles: a stage, a practice, a format group, the format group the others follow,
# which files every pane shows, a collection of rules, one rule, or the rules only the whole working copy finds.
SelectionPart = Literal["stage", "practice", "format", "master", "files", "rules", "rule", "cross_file", "rules_counted"]
SELECTION_PARTS = ("stage", "practice", "format", "master", "files", "rules", "rule", "cross_file", "rules_counted")
# The format group a stage's fidelities are aligned from while no person made another the master (the person,
# 2026-12-16: "discovery --> diagram / spec-> markdown (expect UX-> claude aritifact) / imple-> code"); a master a person
# makes is the master of every fidelity.
STAGE_MASTERS = {DISCOVERY: "diagram", SPECIFICATION: "markdown", IMPLEMENTATION: "code", HARDENING: "code"}
# A practice whose stage is drawn first: UX's Specification, its mockup, is the Claude artifact, the design canvas.
PRACTICE_STAGE_MASTERS = {("ux", SPECIFICATION): "diagram"}

# Which files every pane shows, one of them at a time: every file in the session's folders, whatever else is chosen; those
# of the chosen stages, practices, fidelities and formats; or of these, the ones changed since the last commit.
FilesShown = Literal["all", "session", "changes"]
ALL_FILES, SESSION_FILES, CHANGES = FILES_SHOWN = ("all", "session", "changes")


class UnknownSelectionPart(ValueError):
    """A press named a part of the guidance selection there is none of: the parts are stage, practice, format, and files."""

    def __init__(self, part: str) -> None:
        super().__init__(f"no part {part!r} of the guidance selection; the parts are {', '.join(SELECTION_PARTS)}")
        self.part = part


class UnknownSelectionName(LookupError):
    """A press named a stage, practice, or format group the selection does not offer, such as the format drawio (a
    chip stands for its group, diagram) or the stage Discovery (a stage is pressed by its name, discovery)."""

    def __init__(self, part: str, name: str, offered: list[str]) -> None:
        super().__init__(f"the guidance selection offers no {part} {name!r}: it offers {', '.join(offered) or 'none'}")
        self.part = part
        self.name = name
        self.offered = offered


class StageSelection:
    """One stage of the approach, selected or not: its fidelities show and its work is acted on while it is."""

    def __init__(self, name: str, title: str, is_selected: bool) -> None:
        self._name = name
        self._title = title
        self._is_selected = is_selected

    @property
    @data_field
    def name(self) -> str:
        """The stage as a fidelity's **Stage:** names it, such as `discovery`: what a selection change names."""
        return self._name

    @property
    @data_field
    def title(self) -> str:
        """The stage as a board heads its column, such as `Discovery`."""
        return self._title

    @property
    @data_field
    def is_selected(self) -> bool:
        return self._is_selected


class PracticeSelection:
    """One practice, selected or not: selected is the session working on it, so its fidelities of the stages selected
    show and are acted on."""

    def __init__(self, output: PracticeSessionOutput, selection: GuidanceSelection) -> None:
        self._output = output
        self._selection = selection

    @property
    @data_field
    def key(self) -> str:
        return self._output.name

    @property
    @data_field
    def short_name(self) -> str:
        return self._output.short_name

    @property
    @data_field
    def colour(self) -> str:
        return self._output.colour

    @property
    @data_field
    def is_selected(self) -> bool:
        return self._output.enabled

    @property
    @data_field
    def violation_count(self) -> int:
        """How many violations the counts of this practice's rules count, each once however many of its chosen
        collections carry its rule: what its chip shows, and what the Knowledge Graph app counts on its root."""
        return len(self._selection.violations_counted_on(self.key))


class FormatGroup:
    """One group of formats some fidelities offer, such as markdown, code, or a diagram's drawio and whiteboard, as each
    of them works in it in the session: chosen as its chip was last pressed on the chat bar, and before anyone pressed
    it while every one of them has a format of the group chosen, and for a diagram every format of it the fidelity
    writes. It is the one format chip: the chat bar's chips read it as it is, and an action bar's chip (*FormatChoice*,
    space/kanban) is one with how many of its fidelities have made a file in it."""

    def __init__(self, label: str, offering: list[FidelityGuidance], pressed: bool | None = None) -> None:
        self._label = label
        self._offering = list(offering)
        # The chip as the chat bar last pressed it; none for a chip never pressed, which reads from the fidelities.
        self._pressed = pressed
        self._is_master = False
        self._master_at: list[str] = []
        # Where a fidelity's format stands against the change log, asked only when a chip reads how far it has written;
        # none for a chip that shows no standing, as an action bar's.
        self._standing: Callable[[FidelityGuidance, str], FormatState] | None = None

    @classmethod
    def every(cls, fidelities: list[FidelityGuidance], chips: dict[str, bool] | None = None) -> list[FormatGroup]:
        """A group for each group of formats the fidelities offer, in the order the groups come, each with the
        fidelities that offer it and its chip as chips last pressed it."""
        offered = [Format(name) for fidelity in fidelities for name in fidelity.session_output.offered_formats]
        labels = [label for label, _ in sorted(dict.fromkeys((each.group, each.group_order) for each in offered), key=lambda group: group[1])]
        pressed = chips or {}
        return [cls(label, [fidelity for fidelity in fidelities if any(Format(name).group == label for name in fidelity.session_output.offered_formats)], pressed.get(label)) for label in labels]

    @property
    @data_field
    def label(self) -> str:
        return self._label

    @property
    def offering(self) -> list[FidelityGuidance]:
        return list(self._offering)

    @property
    @data_field
    def offered(self) -> int:
        """How many of the fidelities offer the group."""
        return len(self._offering)

    @property
    @data_field
    def formats(self) -> list[str]:
        """The formats each fidelity uses from the group, each once: what an action sends while the group is chosen, the
        action running once for each."""
        return list(dict.fromkeys(name for fidelity in self._offering for name in fidelity.session_output.formats.used_from(self.in_group(fidelity))))

    @property
    @data_field
    def is_chosen(self) -> bool:
        """Whether the chip is on: as it was last pressed, else whether the group is chosen for every fidelity offering
        it. A fidelity that cannot follow a press keeps its formats, so the chip, not the fidelities, says what is on."""
        if self._pressed is not None:
            return self._pressed
        return all(fidelity.session_output.formats.is_chosen_from(self.in_group(fidelity)) for fidelity in self._offering)

    @property
    @data_field
    def is_master(self) -> bool:
        """Whether the group is the master, the one chosen group the others follow: one at a time, never one left out."""
        return self._is_master

    @property
    @data_field
    def master_at(self) -> list[str]:
        """The titles of the stages in view whose fidelities are aligned from this group, such as `Discovery`: every one
        for the master, and for a group that leads only some stages, those, so a chip says it is their master alone."""
        return list(self._master_at)

    @property
    @data_field
    def behind(self) -> int:
        """How many changes the group has not written: as many as the format of it furthest behind, of each fidelity
        offering it, switched on or off, since every fidelity of a practice writes the same changes. The guidance panel's
        chip shows the count, and a press on it writes them (``GuidanceSelection.synch``)."""
        return max((state.behind for state in self._standings), default=0)

    @property
    @data_field
    def failure(self) -> str:
        """What failed on the last write of a format of the group, such as a file changed by hand that the waiting edit
        cannot be written over; empty when none failed."""
        return next((state.failure for state in self._standings if state.failure), "")

    @property
    def _standings(self) -> list[FormatState]:
        if self._standing is None:
            return []
        return [self._standing(fidelity, name) for fidelity in self._offering for name in self.in_group(fidelity)]

    def stand_against(self, standing: Callable[[FidelityGuidance, str], FormatState]) -> None:
        """Read how far each of the group's formats has written through standing, a fidelity's format's place against the
        change log."""
        self._standing = standing

    def make_master(self) -> None:
        self._is_master = True

    def make_master_at(self, stages: list[str]) -> None:
        """Make the group the one the fidelities of stages are aligned from."""
        self._master_at = list(stages)

    def choose(self, is_chosen: bool) -> None:
        """Choose every format each fidelity offering the group would use from it, or leave out every one chosen."""
        for fidelity in self._offering:
            fidelity.session_output.formats.choose_from(self.in_group(fidelity), is_chosen)

    def in_group(self, fidelity: FidelityGuidance) -> list[str]:
        """The formats fidelity offers in the group."""
        return [name for name in fidelity.session_output.offered_formats if Format(name).group == self._label]


class GuidanceSelection:
    """The session's guidance selection, which the session holds and which changes itself: each stage and practice
    selected or not, the formats the fidelities they cover offer, each selected or not, those fidelities, the command
    each action runs on them, and the version every change raises. Each answer reads it from the session's record as it
    is then."""

    # The stage the session's ticket stands in, which the board keeps and registers how to read
    # (``start_on_ticket_stage_with``): before anyone chose stages, the selection shows that stage selected, so turning
    # every stage off later shows none. None registered, as in a process that loads no board, there is no such stage.
    _ticket_stage: ClassVar[Callable[[Session], str]] = staticmethod(lambda session: "")

    def __init__(self, session: Session) -> None:
        self._session = session
        # The session's overlays last named, with what each pattern gives the graph (``_overlays_chosen``).
        self._overlays_made: tuple[tuple[str, ...], tuple[GraphOverlay, ...]] | None = None
        # The ticket's stage, read once for each answer: reading it reads the board.
        self._ticket_stage_read: HeldForAnswer[str] = HeldForAnswer()
        # The violations counted on each practice, by its key, asked of the live graph once for each answer: every
        # practice's chip and the Knowledge Graph's totals read them.
        self._counted_by_practice: HeldForAnswer[dict[str, list[HeldViolation]]] = HeldForAnswer()

    @classmethod
    def start_on_ticket_stage_with(cls, stage_of: Callable[[Session], str]) -> None:
        """Have every selection read the stage a session's ticket stands in through stage_of, such as `Discovery`."""
        cls._ticket_stage = staticmethod(stage_of)

    @property
    @data_field
    def version(self) -> int:
        """Raised by every change, so a page that drew version N waits for N + 1 and ignores any answer older."""
        return self._session.record.fields.guidance.version

    @property
    @data_field
    def is_stage_chosen(self) -> bool:
        """Whether stages were ever selected for the session, none included: before that, the stage the session's ticket
        is in shows selected."""
        return self._session.record.fields.guidance.stages is not None

    @property
    @data_field
    def stages(self) -> list[StageSelection]:
        chosen = self._chosen_stages or []
        return [StageSelection(stage.name, stage.title, stage.name in chosen) for stage in STAGES]

    @property
    @data_field
    def covered_stages(self) -> list[str]:
        """The titles of the stages the selection covers, in the board's order: those selected, every stage while none
        is, as the chat bar heads its dots and the stages whose fidelities it shows."""
        chosen = self._chosen_stages or [stage.name for stage in STAGES]
        return [stage.title for stage in STAGES if stage.name in chosen]

    @property
    @data_field
    def practices(self) -> list[PracticeSelection]:
        return [PracticeSelection(output, self) for output in self._outputs]

    @property
    @data_field
    def formats(self) -> list[FormatGroup]:
        """The format groups the covered fidelities offer, each chosen or not, one of those chosen the master: the one a
        person made the master while it is chosen, even where a stage in view offers it not, so its next press sets it
        off (card 7dc6d5102729); else the one group leading every stage in view, when one does."""
        groups = FormatGroup.every(self.covered, self._chips)
        led = self._stages_led_by(groups)
        for group in groups:
            group.make_master_at(led.get(group.label, []))
            group.stand_against(self._format_state)
        made = self._session.record.fields.guidance.master_format
        master = next((group for group in groups if group.label == made and group.is_chosen), None)
        if master is None and len(led) == 1:
            master = next(group for group in groups if group.label in led)
        if master is not None:
            master.make_master()
        return groups

    @property
    @data_field
    def changes_at(self) -> int:
        """The position of the last change of the session graph's change log: a page that drew the formats' standing at
        it waits for the log to move past it (``wait_past``), since every edit changes how far a format switched off is
        behind."""
        return self._session.session_graph.changes.last_position

    def _format_state(self, fidelity: FidelityGuidance, format: str) -> FormatState:
        """Where fidelity's format stands against the change log: from the graph, with the files that wait to be
        written, once it is made; from the log alone before, never making the graph."""
        written = FidelityFormat.of(fidelity, format)
        active = format in fidelity.session_output.chosen_formats
        graph = self._session.session_graph.made
        if graph is None:
            return self._session.session_graph.changes.state_of(written, active)
        return graph.format_state(written, active)

    def synch(self, label: str, call: ToolCall | None, alone: bool = False) -> GuidanceSelection:
        """Write every change the format group called label has not written, as a press on its chip's count asks: a group
        switched off is switched on first, as toggle chooses it, since only a format switched on writes; then the graph
        writes what each format switched on has not (graph.synch). Raise the version, so every page hears how far each
        format now stands. A label no group has is refused (*UnknownSelectionName*), so nothing is written."""
        group = next((group for group in self.formats if group.label == label), None)
        if group is None:
            raise UnknownSelectionName("format", label, [group.label for group in self.formats])
        if not group.is_chosen:
            self.toggle("format", label, alone)
        self._session.session_graph.graph.synch(call)
        self.changed()
        return self

    @property
    @data_field
    def are_rules_counted(self) -> bool:
        """Whether the session counts and shows violations of rules at all (Rules): while off, every count is 0 and no
        pane reads a file with its rules."""
        return self._session.rules_chosen.are_counted

    def _stages_led_by(self, groups: list[FormatGroup]) -> dict[str, list[str]]:
        """The titles of the stages whose covered fidelities each group leads, by its label, as format alignment leads
        each fidelity from the groups chosen of those it offers; one label while every fidelity is led from the same."""
        led: dict[str, list[str]] = {}
        for fidelity in self.covered:
            chosen = [group.label for group in groups if group.is_chosen and fidelity in group.offering]
            leading = self.leading_group(fidelity, chosen)
            if leading:
                led.setdefault(leading, [])
                led[leading] += [] if fidelity.stage in led[leading] else [fidelity.stage]
        return {label: [stage.title for stage in STAGES if stage.name in stages] for label, stages in led.items()}

    def leading_group(self, fidelity: FidelityGuidance, chosen: Iterable[str]) -> str:
        """The format group fidelity's formats are aligned from, of the groups chosen for it: the master a person made,
        the master of every fidelity; else its stage's master; else the first chosen in the order its files are shown
        (``Format.FILE_ORDER``); none while no group is chosen. Format alignment and the format chips both ask it, so
        the chip marked Master is the format the others are rendered from."""
        offered = list(dict.fromkeys(chosen))
        practice = fidelity.practice_guidance.key if fidelity.practice_guidance is not None else ""
        stage_master = PRACTICE_STAGE_MASTERS.get((practice, fidelity.stage), STAGE_MASTERS.get(fidelity.stage, ""))
        preferred = [self._session.record.fields.guidance.master_format, stage_master, *Format.FILE_ORDER]
        return next((group for group in preferred if group and group in offered), offered[0] if offered else "")

    @property
    def formats_shown(self) -> list[str]:
        """The format groups whose files and nodes every page shows, by label, once a person pressed a chip off: the
        others offered. Empty, so every format shows, until then and while no chip is left on. A fidelity that could not
        follow a press keeps its formats, so a page reads this and not what the fidelities chose."""
        labels = [group.label for group in self.formats]
        shown = [label for label in labels if self._chips.get(label) is not False]
        return shown if len(shown) < len(labels) else []

    @property
    @data_field
    def files_shown(self) -> FilesShown:
        """Which files every pane of the guidance page shows; those of the chosen stages, practices, fidelities and
        formats before anyone chose."""
        chosen = self._session.record.fields.guidance.files_shown
        return chosen if chosen in FILES_SHOWN else SESSION_FILES

    @property
    @data_field
    def rules(self) -> list[RulesCollection]:
        """The rules every pane can show for this selection, each collection on or off with its rules and how many
        violations the live graph holds of them: each selected practice's shared rules, then each covered fidelity's own,
        in stage order. Each collection is the checkout's main session's, shared, and asks the calling session whether it
        is on, so outside any call this session is made the one asked (``CheckoutGraph.asked_for``)."""
        checkout_graph = self._session.session_graph.checkout_graph
        if checkout_graph is not None:
            checkout_graph.asked_for(self._session)
        covered = self.covered
        practices = list({id(fidelity.practice_guidance): fidelity.practice_guidance for fidelity in covered}.values())
        collections = [*(practice.rules for practice in practices), *(fidelity.rules for fidelity in covered)]
        return [collection for collection in collections if isinstance(collection, RulesCollection) and collection.entries]

    @property
    def violations_counted(self) -> list[HeldViolation]:
        """Each violation the counts of rules shows count (``RulesCollection.violations_counted``), those of each
        selected practice's shared rules and each covered fidelity's, whatever is shown, once: a rule two chosen fidelities
        of a practice carry, such as Clean Engineering's model and code, counts on each fidelity's rules, but a violation
        of it is one violation, told apart by what it breaks and where. The Knowledge Graph app adds these up on its nodes
        and each practice's chip counts them (*PracticeSelection.violation_count*), so the two show one count."""
        return [violation for counted in self._counted.values() for violation in counted]

    def violations_counted_on(self, practice: str) -> list[HeldViolation]:
        """Each violation counted (``violations_counted``) on the nodes of practice, by its key, such as `stories`: what
        its chip counts; none for a practice whose rules the selection does not show."""
        return list(self._counted.get(practice, []))

    @property
    def _counted(self) -> dict[str, list[HeldViolation]]:
        return self._counted_by_practice.get(self._session.answer, self._count_by_practice)

    def _count_by_practice(self) -> dict[str, list[HeldViolation]]:
        """The violations counted on each practice, by its key: the live graph asked once for the practice, for every rule
        any of its collections shown counts (*RulesCollection.slugs_counted_by*). The live graph holds each violation
        once (*SessionGraph.violations_held*), so a rule two collections carry is asked for once and its violation is
        counted once, with no identity of the violation's own to tell two apart."""
        chosen = self._session.rules_chosen
        slugs: dict[str, set[str]] = {}
        for collection in self.rules:
            slugs.setdefault(collection.practice_key, set()).update(collection.slugs_counted_by(chosen))
        return {practice: chosen.violations_of(practice, sorted(counted)) for practice, counted in slugs.items()}

    @property
    @data_field
    def is_counting(self) -> bool:
        """Whether the rules are being counted over every file now (*SessionGraph.count_rules_over_every_file*): every
        count shows as not yet counted until it ends and the selection's version is raised."""
        return self._session.session_graph.is_counting

    @property
    @data_field
    def is_cross_file(self) -> bool:
        """Whether every pane shows, beside each file's own broken rules, those only the whole working copy finds."""
        return self._session.rules_chosen.is_cross_file

    @property
    @data_field
    def shows_scenarios(self) -> bool:
        """Whether the stages chosen show the scenarios a story holds, so every page that draws stories, such as the
        Story UI, shows or hides them as this says: shown while every node type shows, else while the types the
        fidelities covered write hold the scenario's. Discovery alone shows stories without their scenarios (the person,
        2026-12-17)."""
        types = self.node_types_shown
        return not types or any(node_type in types for node_type in SchemaKey("scenario").node_types)

    @property
    @data_field
    def change_count(self) -> int:
        """How many files of the session's folders changed since the last commit, whatever is chosen."""
        return len(self._uncommitted.files())

    @property
    @data_field
    def changes_mark(self) -> str:
        """A short text that differs whenever those files do: a page that drew it waits for the next change with it."""
        return self._uncommitted.mark

    @property
    def graph_filter(self) -> dict[str, list[str]] | None:
        """What the selection narrows every view of the knowledge graph to, as the graph's filter takes it: the node types
        the fidelities covered write (``node_types_shown``), the format groups shown, and the files a node must be written
        in, those of the fidelities covered while a stage is off, and of these the ones changed while only the changes
        show; the node types alone while every file shows. Two stages write nodes of one type, such as the scenario of a scenarios file
        and that of a story test, so the files tell them apart. None when no file shows, so no node does. No answer of the
        selection holds it, since which fidelity a file is of can wait for the graph."""
        if self.files_shown == ALL_FILES:
            # Every file shows, yet a stage left out still hides the node types only it writes: Discovery alone shows
            # stories without their scenarios whatever files are shown (the person, 2026-12-17).
            types = self.node_types_shown
            return {"types": types} if types else {}
        chosen = {"types": self.node_types_shown, "formats": self.formats_shown}
        files = self._files_shown_of(are_all_covered=not chosen["types"])
        if files is not None:
            if not files:
                return None
            chosen["written_in"] = files
            # Of a few files changed, the folders the graph has not read yet say nothing, so no view stands them in its tree.
            chosen["paths"] = files if self.files_shown == CHANGES else []
        return {key: named for key, named in chosen.items() if named}

    def _files_shown_of(self, are_all_covered: bool) -> list[str] | None:
        """The files Session files lists, or Changes of them, named from the folder the session works in, as the nodes of
        its graph name theirs; none named when no file is left out."""
        changed = self._uncommitted.from_work_root if self.files_shown == CHANGES else None
        if are_all_covered:
            return changed
        files = self._session.session_files
        listed = files.named_from_work_root(entry.path for entry in files.listed_by(self.listing(self.fidelities), files.in_roots()) if entry.is_listed)
        return listed if changed is None else sorted(set(changed) & set(listed))

    @property
    def node_types_shown(self) -> list[str]:
        """The node types the fidelities covered write, as each practice's schema declares them: those a fidelity
        creates and those of a lower one, which it builds out, so Discovery shows stories without their scenarios. A
        type whose schema names no fidelity, such as a context mapping, shows with any of its practice's. With them, the
        types each pattern the session overlays adds that refine a type shown, or that refine none and that no fidelity
        creates (SchemaOverlays.node_types_shown_with), so a view kept to these types by name keeps an overlay's nodes,
        such as the cdd_tool overlay's domain module. Empty, so every type shows, while every fidelity of the practices
        selected is covered."""
        covered = self.covered
        if len(covered) == len(self._of_practices_in(STAGES.names)):
            return []
        selected: dict[str, set[str]] = {}
        for fidelity in covered:
            selected.setdefault(fidelity.practice_guidance.key, set()).add(fidelity.name)
        shown: set[str] = set()
        overlays = self._overlays_chosen()
        for practice in {fidelity.practice_guidance.key: fidelity.practice_guidance for fidelity in covered}.values():
            writing = practice.schema.node_fidelities(list(practice.fidelities.entries))
            keys = {key for key in practice.schema.types if key not in writing or selected[practice.key].intersection(writing[key])}
            shown.update(node_type for key in keys for node_type in SchemaKey(key).node_types)
            if overlays:
                shown.update(SchemaOverlays(practice.key, overlays).node_types_shown_with(practice.schema, keys))
        return sorted(shown)

    def _overlays_chosen(self) -> tuple[GraphOverlay, ...]:
        """What each pattern the session overlays on its graph gives it, made once for each choice of overlays, since
        every view of the graph asks for the node types shown."""
        named = tuple(self._session.overlays)
        if self._overlays_made is None or self._overlays_made[0] != named:
            patterns = self._session.pattern_overlays().patterns if named else []
            self._overlays_made = (named, tuple(pattern.graph_overlay for pattern in patterns))
        return self._overlays_made[1]

    @property
    @data_field
    def fidelities(self) -> list[str]:
        """The fidelities the stages and practices selected translate to, by slug, in stage order: what the dots stand
        for, what an action runs on, and whose files a page lists. A filter with nothing selected filters nothing, so no
        stage selected means every stage, and no practice selected every practice."""
        return [fidelity.slug for fidelity in self.covered]

    @property
    @data_field
    def commands(self) -> dict[str, str]:
        """The command a chat runs for each action on a fidelity, on the fidelities selected, with the formats chosen for
        an action that takes them: those whose chips are on, which the play button runs."""
        return self.commands_on(self.covered, self._chips)

    @property
    def covered(self) -> list[FidelityGuidance]:
        return self._of_practices_in(self._chosen_stages or [stage.name for stage in STAGES])

    @property
    def fidelities_of_practices(self) -> list[str]:
        """The fidelities of the practices selected in every stage, by slug: those a page's link may list before anyone
        chose stages, when only a practice turned off narrows what it names."""
        return [fidelity.slug for fidelity in self._of_practices_in([stage.name for stage in STAGES])]

    def format_groups_of(self, slug: str) -> list[FormatGroup]:
        """The groups of formats the fidelity called slug offers, of a practice selected in any stage, each chosen or not
        for that fidelity alone in the session: what a page lists its files in, as its own chips show, whatever the
        stage's other fidelities chose. None for a fidelity of no practice selected."""
        return FormatGroup.every([fidelity for fidelity in self._of_practices_in([stage.name for stage in STAGES]) if fidelity.slug == slug])

    def formats_declaring(self, slug: str, path: str) -> list[str]:
        """The formats the fidelity called slug, of a practice selected in any stage, declares path in, by name, as its
        outputs name them: a UX mockup's ``canvas.json`` is its ``claude_artifact``, which its extension calls json, so
        a page lists it under the diagram chip. None for a path it declares in no format, or one only an output named
        for what it holds names, such as the story map's ``thin_slice``, whose files are in the format their extension
        names."""
        return [
            label for fidelity in self._of_practices_in([stage.name for stage in STAGES]) if fidelity.slug == slug
            for label in fidelity.outputs if Format(label).is_offered and fidelity.declared.includes(path, label)
        ]

    def _of_practices_in(self, stages: list[str]) -> list[FidelityGuidance]:
        """The fidelities of the practices selected (every practice while none is) in stages, in stage order."""
        outputs = [output for output in self._outputs if output.enabled] or self._outputs
        return [fidelity for stage in STAGES if stage.name in stages for output in outputs for fidelity in output.guidance.fidelities.entries.values() if fidelity.stage == stage.name]

    def command(self, action: str, fidelities: list[FidelityGuidance] | None = None) -> str:
        """The command that runs action on fidelities in this session; with none given, on the ones selected in the
        formats whose chips are on, as the play button runs it."""
        return (self.commands if fidelities is None else self.commands_on(fidelities))[action]

    def commands_on(self, fidelities: list[FidelityGuidance], chips: dict[str, bool] | None = None) -> dict[str, str]:
        """The command that runs each action on a fidelity on fidelities in this session, one command for them all so
        the chat works on them in one turn. Each names the session, because the chat that runs it can have another
        session open; an action that takes formats names the formats chosen for them in the session (``format=``), and
        any other works in the format each fidelity keeps. chips, the chat bar's chips as last pressed, decide which groups
        are chosen; without them, the formats each fidelity keeps do."""
        named = " ".join(fidelity.slug for fidelity in fidelities)
        session = self._session.session_file_from_project
        formats = list(dict.fromkeys(name for group in FormatGroup.every(fidelities, chips) if group.is_chosen for name in group.formats))
        taking = {action.name for action in ACTION_CATALOGUE.taking_formats}
        chosen = f" format={','.join(formats)}" if formats else ""
        return {
            action.name: f"/actions-{action.name} {named} session={session}{chosen if action.name in taking else ''}"
            for action in ACTION_CATALOGUE.on_fidelities
        }

    def listing(self, linked: list[str]) -> FileListing:
        """What a page lists of the session's files for this selection and linked, the fidelities its link names."""
        return FileListing(self, linked, self._uncommitted if self._session.is_repository else None, self._session.paths, self._session.filter)

    def toggle(self, part: SelectionPart, name: str, alone: bool = False) -> GuidanceSelection:
        """Select the stage, practice, or format group called name beside those selected, or alone in their place, or no
        longer; before anyone chose stages, a stage toggles beside the one the session's ticket stands in. Of the files
        every pane shows, name takes the place of the one before, and pressed again leaves Session files. The selection
        it toggles is read while session.json is held, so a press another chat or page makes at the same moment is kept
        beside this one."""
        if part not in SELECTION_PARTS:
            raise UnknownSelectionPart(part)
        if part == "files":
            self._show_files(name)
            return self
        if part in ("rules", "rule", "cross_file", "rules_counted"):
            self._turn_rules(part, name)
            return self
        if part == "master":
            self._select_while_held(lambda: self._mastered(name), f"guidance master {name} made", master=name)
            return self
        self._select_while_held(lambda: self._toggled(part, name, alone), f"guidance {part} {name} toggled")
        return self

    def _mastered(self, name: str) -> tuple[None, None, list[str]]:
        """The format groups selected once the group called name is the master: chosen as well when it was left out,
        since a format left out is never the master. A name no group has is refused (*UnknownSelectionName*)."""
        offered = [(group.label, group.is_chosen) for group in self.formats]
        if name not in [label for label, _ in offered]:
            raise UnknownSelectionName("master", name, [label for label, _ in offered])
        selected = [label for label, is_chosen in offered if is_chosen]
        return None, None, selected if name in selected else [*selected, name]

    def _turn_rules(self, part: SelectionPart, name: str) -> None:
        """Turn the collection of rules known by name, such as stories/story_map, or the rule known by name, such as
        stories/story_map/verb-noun-format, the other way, or Cross-file; a name the selection does not show is refused
        (*UnknownSelectionName*), so nothing is written. Each is turned in this session's own choice of rules, never the
        one its practices would ask of whichever session calls, since they are the checkout's main session's, shared."""
        chosen = self._session.rules_chosen
        if part == "cross_file":
            chosen.turn_cross_file_on(not chosen.is_cross_file)
            return
        if part == "rules_counted":
            chosen.count(not chosen.are_counted)
            return
        collections = self.rules
        if part == "rules":
            found = next((collection for collection in collections if collection.key == name), None)
            if found is None:
                raise UnknownSelectionName(part, name, [collection.key for collection in collections])
            chosen.turn_collection_on(found.key, not chosen.collection_on(found.key))
            return
        rule = next((rule for collection in collections for rule in collection if rule.key == name), None)
        if rule is None:
            raise UnknownSelectionName(part, name, [rule.key for collection in collections for rule in collection])
        chosen.turn_rule_off(rule.key, not chosen.rule_off(rule.key))

    def _show_files(self, name: str) -> None:
        if name not in FILES_SHOWN:
            raise UnknownSelectionName("files", name, list(FILES_SHOWN))

        def chosen(fields: SessionFields) -> None:
            fields.guidance.files_shown = SESSION_FILES if fields.guidance.files_shown == name else name

        self._session.record.update(chosen, f"guidance files {name} pressed")
        self.changed()

    def _toggled(self, part: SelectionPart, name: str, alone: bool) -> tuple[list[str] | None, list[str] | None, list[str] | None]:
        """The stages, practices, and format groups selected once name, of part, is toggled, None for the parts it leaves
        as they are; selected alone, it takes the place of the others of its part. A name the part does not offer is refused (*UnknownSelectionName*), so nothing is written."""
        offered = {
            "stage": lambda: [(stage.name, stage.is_selected) for stage in self.stages],
            "practice": lambda: [(practice.key, practice.is_selected) for practice in self.practices],
            "format": lambda: [(group.label, group.is_chosen) for group in self.formats],
        }[part]()
        if name not in [each for each, _ in offered]:
            raise UnknownSelectionName(part, name, [each for each, _ in offered])
        selected = [each for each, is_selected in offered if is_selected]
        toggled = [each for each in selected if each != name] if name in selected else [*([] if alone else selected), name]
        return (toggled if part == "stage" else None, toggled if part == "practice" else None, toggled if part == "format" else None)

    def select(self, stages: list[str] | None, practices: list[str] | None, formats: list[str] | None) -> None:
        """Select exactly these stages, practices, and format groups, each list in place of what was selected and a list
        left out unchanged, in one write of the session's record, raising the version once for the whole change."""
        self._select_while_held(lambda: (stages, practices, formats), f"guidance stages {stages}, practices {practices}, formats {formats}")

    def _select_while_held(self, choice: Callable[[], tuple[list[str] | None, list[str] | None, list[str] | None]], said: str, master: str | None = None) -> None:
        """Select the stages, practices, and format groups choice answers, each list in place of what was selected and
        None left unchanged, in one write of the session's record, raising the version once. choice, and the formats
        each fidelity keeps, are worked out from session.json as the held change reads it, never from a read before.

        The stages, practices and chips pressed are recorded first, and always (issue #146): they are what the chat bar
        shows and what the play button runs on. Changing each fidelity's formats to follow the chips comes after, and
        when it fails it is logged in session.err and leaves the formats as they were, never the press undone."""
        not_followed: list[BaseException] = []

        def selected(fields) -> None:
            # Read the selection again from the file the change holds: another press may have written since this
            # answer last read it.
            self._session.record.read_again()
            stages, practices, formats = choice()
            groups = {group.label: group for group in self.formats} if formats is not None else {}
            if practices is not None:
                for output in self._outputs:
                    fields.practice(output.name).enabled = output.name in practices
            if stages is not None:
                fields.guidance.stages = [stage for stage in STAGES.names if stage in stages]
            if formats is not None:
                fields.guidance.chips = {**fields.guidance.chips, **{label: label in formats for label in groups}}
                self._keep_drawn_from(fields, master is not None)
                self._keep_master(fields, formats, master)
            try:
                chosen_formats = self._format_fields(groups, formats or [])
                self._followed_in_log(groups, chosen_formats)
            except Exception as failure:  # noqa: BLE001 - a fidelity's formats never stop the press; the failure is logged
                not_followed.append(failure)
                return
            for (practice, fidelity), chosen in chosen_formats.items():
                fields.practice(practice).fidelity(fidelity).formats = chosen

        self._session.record.update(selected, said)
        for failure in not_followed:
            self._session.log.by(None).failure(failure, tool="session.toggle_guidance formats")
        self.changed()

    def _keep_drawn_from(self, fields, is_master_made: bool) -> None:
        """Keep, for each fidelity covered whose formats format alignment compares (``FidelitySessionOutput.is_compared``,
        the one test Align keeps a master by), the master it is drawn from before another is made the master, so its
        formats are drawn from the new master at the next alignment; and let go of a master kept for a fidelity whose
        formats are compared nowhere, as a session an older CDD saved can keep one: nothing of it was drawn from any
        master, so a format chosen or made the master later is compared with what it holds, never drawn over it. Both
        are decided before this press changes any fidelity's formats."""
        for fidelity in self.covered:
            kept = fields.practice(fidelity.practice_guidance.key).fidelity(fidelity.name)
            if not (kept.drawn_from or is_master_made):
                continue
            if not fidelity.session_output.is_compared:
                if kept.drawn_from:
                    kept.drawn_from = ""
            elif is_master_made and not kept.drawn_from:
                groups = [Format(name).group for name in fidelity.session_output.chosen_formats]
                kept.drawn_from = self.leading_group(fidelity, groups)

    def _keep_master(self, fields, formats: list[str], master: str | None) -> None:
        """Make master the master, when one is given, and let go of the master a person made once it is left out, so
        set on again it is not the master until made so again."""
        made = fields.guidance.master_format if master is None else master
        fields.guidance.master_format = made if made in formats else ""

    def _followed_in_log(self, groups: dict[str, FormatGroup], chosen_formats: dict[tuple[str, str], list[str]]) -> None:
        """Have the change log follow the formats each fidelity a group offers is about to keep chosen (chosen_formats,
        by its practice and name), as its own toggle has it follow them (``FidelitySessionOutput.follow_in_log``), before
        the session says so."""
        offering = {(fidelity.practice_guidance.key, fidelity.name): fidelity.session_output for group in groups.values() for fidelity in group.offering}
        for key, chosen in chosen_formats.items():
            now = offering[key].chosen_formats
            offering[key].follow_in_log([name for name in chosen if name not in now], [name for name in now if name not in chosen])

    def _format_fields(self, groups: dict[str, FormatGroup], formats: list[str]) -> dict[tuple[str, str], list[str]]:
        """The formats each fidelity offering a group keeps chosen once exactly the groups called formats are chosen,
        by its practice and name: a group chosen adds what each fidelity would use from it, one left out takes away
        what each has chosen from it. A fidelity always writes in at least one format (pip-4), so one that would be left
        none keeps the formats it has, while every other fidelity of the group follows (issue #146)."""
        chosen: dict[tuple[str, str], list[str]] = {}
        for label, group in groups.items():
            is_chosen = label in formats
            if group.is_chosen == is_chosen:
                continue
            for fidelity in group.offering:
                key = (fidelity.practice_guidance.key, fidelity.name)
                kept = chosen.get(key, list(fidelity.session_output.chosen_formats))
                in_group = group.in_group(fidelity)
                wanted = fidelity.session_output.formats.wanted_from(in_group)
                followed = [name for name in kept if name not in in_group] + (wanted if is_chosen else [])
                chosen[key] = followed or kept
        return chosen

    @property
    def leading_told(self) -> list[str]:
        """The stage:group pairs, such as `Discovery:diagram`, the person was told format alignment draws from."""
        return self._session.record.fields.guidance.leading_told

    def told_once(self, text: str, told: list[str]) -> str:
        """text, kept as told with the stage:group pairs told, so the person hears it once; none for no text."""
        if text:
            self._session.record.update(lambda fields: setattr(fields.guidance, "leading_told", told), "told which stages are drawn from another format")
        return text

    def changed(self) -> None:
        """Raise the version, so every page waiting on it hears the change."""
        def raised(fields) -> None:
            # Raised from the version the file holds inside the change, so two changes at once raise it twice.
            fields.guidance.version = fields.guidance.version + 1

        self._session.record.update(raised, "guidance version raised")
        _GUIDANCE_CHANGED.tell()

    def wait_past(self, version: int, changes_mark: str = "", changes_at: int = -1) -> None:
        """Return once the version is past version, or, for a page that names the changes it drew (``changes_mark``),
        once other files are changed, or, for one that names the change log's position it drew the formats' standing at
        (``changes_at``), once the log moved past it: at once when it already is, else as soon as a change raises it, else
        after GUIDANCE_WAIT_SECONDS with it unchanged. A version below the one asked about waits too, so a chat bar that
        drew a selection past its session's, as after a session switch, reads again only as often as one that is up to
        date, never in a tight loop, and takes the lower answer when the wait ends. It holds no worker thread of the cdd
        server while it waits (*NewsWaits*)."""
        def is_new() -> bool:
            return self._on_disk() > version or bool(changes_mark) and changes_mark != self.changes_mark or 0 <= changes_at < self.changes_at

        # Woken at once by a change this server makes; a change another process writes is seen within a look.
        NEWS_WAITS.wait(NewsWait(_GUIDANCE_CHANGED, is_new, GUIDANCE_CHECK_SECONDS, GUIDANCE_WAIT_SECONDS))
        self._session.record.read_again()

    def _on_disk(self) -> int:
        """The version as session.json holds it now, read past this answer's reads: another call raises it."""
        return self._session.record.fields_on_disk.guidance.version

    @property
    def _chosen_stages(self) -> list[str] | None:
        """The stages selected; before anyone chose, the one the session's ticket stands in, when it stands in one."""
        saved = self._session.record.fields.guidance.stages
        if saved is not None:
            return saved
        stage = STAGES.of(self._ticket_stage_read.get(self._session.answer, lambda: self._ticket_stage(self._session)).lower())
        return [stage.name] if stage is not None else None

    @property
    def _uncommitted(self) -> UncommittedFiles:
        return self._session.session_files.uncommitted

    @property
    def _chips(self) -> dict[str, bool]:
        """Each format chip pressed on the chat bar, on or off as last pressed, by its group's label."""
        return self._session.record.fields.guidance.chips

    @property
    def _outputs(self) -> list[PracticeSessionOutput]:
        return list(self._session.own_practices.values())


class ViolationsReport:
    """The violations report of the rules the guidance selection shows for one practice, as the right panel lists it: of
    one collection of rules, a practice's shared rules or one fidelity's, or of several fidelities of the practice at
    once, as a count in the Knowledge Graph opens them. It holds its title, each violation of the rules each collection's
    count counts in the files the session lists for its fidelity (every fidelity of the practice the selection covers,
    for its shared rules), each file read in turn through the session's own read, so the report and the counts agree, how
    many files it listed and read, and why each file that could not be read was not. A file listed but not there yet is
    not read."""

    def __init__(self, session: Session, practice: str, fidelities: list[str]) -> None:
        self._session = session
        self._practice = practice
        self._fidelities = list(fidelities)
        self._violations: list[Violation] = []
        self._files_read = 0
        self._problems: list[str] = []

    @property
    @data_field
    def practice(self) -> str:
        """The key of the practice whose rules it reports, such as `stories`."""
        return self._practice

    @property
    @data_field
    def fidelities(self) -> list[str]:
        """The fidelities whose rules it reports, each named as `story_map` is, or empty for the practice's shared rules."""
        return list(self._fidelities)

    @property
    @data_field
    def title(self) -> str:
        """What the right panel heads it with: the practice and its one fidelity in words, or the practice's shared rules;
        the practice alone in words when it reports several fidelities."""
        practice = self._practice.replace("_", " ")
        if len(self._fidelities) != 1:
            return practice
        fidelity = self._fidelities[0].replace("_", " ") or "shared rules"
        return f"{practice} {fidelity}"

    @property
    @data_field
    def violations(self) -> list[Violation]:
        """Each violation of the rules counted, in the order the files were read: those of each collection not turned off
        alone while it is on, every one of its rules while it is off."""
        return list(self._violations)

    @property
    @data_field
    def files_listed(self) -> int:
        """How many files the session lists for its fidelities, every fidelity of the practice the selection covers for
        its shared rules, that a page lists for the selection and are there to read, counted once for each fidelity."""
        return sum(len(paths) for _, paths in self._reads)

    @property
    @data_field
    def files_read(self) -> int:
        """How many of the files listed were read."""
        return self._files_read

    @property
    @data_field
    def problems(self) -> list[str]:
        """Why each file that could not be read was not, naming the file."""
        return list(self._problems)

    def read(self) -> ViolationsReport:
        """Read each file listed for each fidelity in turn with its rules, through the session's own read of its live
        graph, which is what the counts count, telling whoever listens which file it reads, numbered over every file of
        every fidelity; answer itself."""
        total = self.files_listed
        number = 0
        for slugs, paths in self._reads:
            for path in paths:
                number += 1
                report_progress(f"Reading {number} of {total} files: {path}")
                self._read_file(path, slugs)
        return self

    def _read_file(self, path: str, slugs: set[str]) -> None:
        try:
            found = self._session.file(path, rules=True).violations
        except Exception as failure:  # a file the session cannot read is named in the report, never ends it
            self._problems.append(f"{path} was not read: {failure}")
            return
        self._files_read += 1
        self._violations.extend(shown.violation for shown in found if shown.violation.rule in slugs)

    @functools.cached_property
    def _reads(self) -> list[tuple[set[str], list[str]]]:
        """For each fidelity, the rules its count counts and the files it reads them in."""
        return [(self._slugs_of(fidelity), self._paths_of(fidelity)) for fidelity in self._fidelities]

    def _slugs_of(self, fidelity: str) -> set[str]:
        key = f"{self._practice}/{fidelity}" if fidelity else self._practice
        collection = next((collection for collection in self._session.guidance.rules if collection.key == key), None)
        if collection is None:
            return set()
        return {rule.slug for rule in collection.rules if rule.is_on or not collection.is_on}

    def _paths_of(self, fidelity: str) -> list[str]:
        output = self._session.own_practices.get(self._practice)
        if output is None:
            return []
        guidance = self._session.guidance
        covered = guidance.covered
        listing = guidance.listing([each.slug for each in covered])
        fidelities = [each for each in covered if each.practice_guidance.key == self._practice and (not fidelity or each.name == fidelity)]
        entries = (listing.of_fidelity(each.slug, entry) for each in fidelities for entries in output.of_fidelity(each).written.files_to_review().values() for entry in entries)
        return list(dict.fromkeys(entry.path for entry in entries if entry.exists and entry.is_listed))

