"""Guidance selection — the stages, practices, and formats a session's work shows and acts on.

The chat bar's stage buttons, practice dots, and format chips, and the Files app's toggles, are all one selection the
session holds (``session.guidance``): which stages are selected, which practices the session works on, and which formats
are chosen for the fidelities those cover. A press changes it through ``Session.toggle_guidance``; every change raises
its version once, so a page waiting on ``Session.guidance_selection_after`` hears it at once. It writes the command an
action runs on its fidelities, the one place a command and its ``format=`` are written.
"""
from __future__ import annotations

import functools
import threading
import time
from typing import TYPE_CHECKING, Callable, ClassVar, Literal

from harness.agent_tools.progress import report_progress
from harness.agent_tools.thread_waits import THREAD_WAITS
from harness.graph.pattern_overlays import GraphOverlay
from harness.graph.schema_edges import SchemaKey
from harness.graph.schema_rules import SchemaOverlays
from harness.graph.violation import Violation
from harness.guidance.action_catalogue import ACTION_CATALOGUE
from harness.guidance.rule import HeldViolation, RulesCollection
from harness.guidance.stages import STAGES
from harness.installation.data_class import data_field
from harness.markdown import format as markdown_format
from harness.process.answer_reads import HeldForAnswer
from space.session.practices.file_listing import FileListing
from space.session.practices.formats import Formats
from space.session.practices.practice_session_output import Format

if TYPE_CHECKING:
    from harness.guidance.guidance import FidelityGuidance
    from space.session.files.session_files import UncommittedFiles
    from space.session.practices.practice_session_output import Practice
    from space.session.session import Session
    from space.session.session_record import SessionFields

# How long a page's waiting read of the guidance selection waits for a change before answering it unchanged, and how
# often it looks for a change another process wrote.
GUIDANCE_WAIT_SECONDS = 25
GUIDANCE_CHECK_SECONDS = 1.0
# Wakes every waiting read of a guidance selection this server changed, so none of them checks the disk in a loop.
_GUIDANCE_CHANGED = threading.Condition()

# The part of the selection a press toggles: a stage, a practice, a format group, the format group the others follow,
# which files every pane shows, a collection of rules, one rule, or the rules only the whole working copy finds.
SelectionPart = Literal["stage", "practice", "format", "master", "files", "rules", "rule", "cross_file", "rules_counted"]
SELECTION_PARTS = ("stage", "practice", "format", "master", "files", "rules", "rule", "cross_file", "rules_counted")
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
    def practices(self) -> list[Practice]:
        """Every practice of the session, on or off, as the session holds it."""
        return self._outputs

    @property
    @data_field
    def violation_counts(self) -> dict[str, int]:
        """How many violations each practice's chip shows, by the practice's key (*Practice.violation_count*). It is
        sent here rather than with the practice, so an answer that sends the session's practices counts nothing."""
        return {practice.name: practice.violation_count for practice in self._outputs}

    @property
    @data_field
    def formats(self) -> Formats:
        """The formats the covered fidelities offer, grouped by name, each chip on or off, and the master a person made."""
        return self._session.formats

    @property
    @data_field
    def changes_at(self) -> int:
        """The position of the last change of the session graph's change log: a page that drew the formats' standing at
        it waits for the log to move past it (``wait_past``), since every edit changes how far a format switched off is
        behind."""
        return self._session.session_graph.changes.last_position

    @property
    @data_field
    def are_rules_counted(self) -> bool:
        """Whether the session counts and shows violations of rules at all (Rules): while off, every count is 0 and no
        pane reads a file with its rules."""
        return self._session.rules_chosen.are_counted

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
        and each practice's chip counts them (*Practice.violation_count*), so the two show one count."""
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
        chosen = {"types": self.node_types_shown, "formats": self._session.formats.shown}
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
        return self.commands_on(self.covered, is_pressed=True)

    @property
    def covered(self) -> list[FidelityGuidance]:
        return self._of_practices_in(self._chosen_stages or [stage.name for stage in STAGES])

    @property
    def fidelities_of_practices(self) -> list[str]:
        """The fidelities of the practices selected in every stage, by slug: those a page's link may list before anyone
        chose stages, when only a practice turned off narrows what it names."""
        return [fidelity.slug for fidelity in self._of_practices_in([stage.name for stage in STAGES])]

    def formats_of(self, slug: str) -> list[Format]:
        """The formats the fidelity called slug writes, of a practice selected in any stage, each enabled or not for that
        fidelity alone in the session: what a page lists its files in, as its own chips show, whatever the stage's other
        fidelities chose. None for a fidelity of no practice selected."""
        return [format for fidelity in self._of_practices_in([stage.name for stage in STAGES]) if fidelity.slug == slug for format in fidelity.session_output.formats]

    def formats_declaring(self, slug: str, path: str) -> list[str]:
        """The formats the fidelity called slug, of a practice selected in any stage, declares path in, by name, as its
        outputs name them: a UX mockup's ``canvas.json`` is its ``claude_artifact``, which its extension calls json, so
        a page lists it under the diagram chip. None for a path it declares in no format, or one only an output named
        for what it holds names, such as the story map's ``thin_slice``, whose files are in the format their extension
        names."""
        return [
            label for fidelity in self._of_practices_in([stage.name for stage in STAGES]) if fidelity.slug == slug
            for label in fidelity.outputs if markdown_format.Format(label).is_offered and fidelity.declared.includes(path, label)
        ]

    def _of_practices_in(self, stages: list[str]) -> list[FidelityGuidance]:
        """The fidelities of the practices selected (every practice while none is) in stages, in stage order."""
        outputs = [output for output in self._outputs if output.enabled] or self._outputs
        return [fidelity for stage in STAGES if stage.name in stages for output in outputs for fidelity in output.guidance.fidelities.entries.values() if fidelity.stage == stage.name]

    def command(self, action: str, fidelities: list[FidelityGuidance] | None = None) -> str:
        """The command that runs action on fidelities in this session; with none given, on the ones selected in the
        formats whose chips are on, as the play button runs it."""
        return (self.commands if fidelities is None else self.commands_on(fidelities))[action]

    def commands_on(self, fidelities: list[FidelityGuidance], is_pressed: bool = False) -> dict[str, str]:
        """The command that runs each action on a fidelity on fidelities in this session, one command for them all so
        the chat works on them in one turn. Each names the session, because the chat that runs it can have another
        session open; an action that takes formats names the formats chosen for them in the session (``format=``), and
        any other works in the format each fidelity keeps. is_pressed, for the covered fidelities, has the chat bar's chips
        as last pressed decide which formats are on (*Formats.sent*); without it, the formats each fidelity keeps do."""
        named = " ".join(fidelity.slug for fidelity in fidelities)
        session = self._session.session_file_from_project
        formats = self._session.formats.sent(None if is_pressed else [fidelity.session_output for fidelity in fidelities])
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
            self._session.formats.make_master(name)
            return self
        if part == "format":
            self._session.formats.enable(name, name not in self._session.formats.enabled, alone)
            return self
        self._select_while_held(lambda: self._toggled(part, name, alone), f"guidance {part} {name} toggled")
        return self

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

    def _toggled(self, part: SelectionPart, name: str, alone: bool) -> tuple[list[str] | None, list[str] | None]:
        """The stages and practices selected once name, of part, is toggled, None for the parts it leaves
        as they are; selected alone, it takes the place of the others of its part. A name the part does not offer is refused (*UnknownSelectionName*), so nothing is written."""
        offered = {
            "stage": lambda: [(stage.name, stage.is_selected) for stage in self.stages],
            "practice": lambda: [(practice.name, practice.enabled) for practice in self.practices],
        }[part]()
        if name not in [each for each, _ in offered]:
            raise UnknownSelectionName(part, name, [each for each, _ in offered])
        selected = [each for each, is_selected in offered if is_selected]
        toggled = [each for each in selected if each != name] if name in selected else [*([] if alone else selected), name]
        return (toggled if part == "stage" else None, toggled if part == "practice" else None)

    def select(self, stages: list[str] | None, practices: list[str] | None, formats: list[str] | None) -> None:
        """Select exactly these stages, practices, and formats, each list in place of what was selected and a list left
        out unchanged: the stages and practices in one write of the session's record, the formats through the session's
        formats (*Formats.choose*)."""
        if stages is not None or practices is not None:
            self._select_while_held(lambda: (stages, practices), f"guidance stages {stages}, practices {practices}")
        if formats is not None:
            self._session.formats.choose(formats)

    def _select_while_held(self, choice: Callable[[], tuple[list[str] | None, list[str] | None]], said: str) -> None:
        """Select the stages and practices choice answers, each list in place of what was selected and None left
        unchanged, in one write of the session's record, raising the version once. choice is worked out from
        session.json as the held change reads it, never from a read before."""

        def selected(fields) -> None:
            # Read the selection again from the file the change holds: another press may have written since this
            # answer last read it.
            self._session.record.read_again()
            stages, practices = choice()
            if practices is not None:
                for output in self._outputs:
                    fields.practice(output.name).enabled = output.name in practices
            if stages is not None:
                fields.guidance.stages = [stage for stage in STAGES.names if stage in stages]

        self._session.record.update(selected, said)
        self.changed()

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
        with _GUIDANCE_CHANGED:
            _GUIDANCE_CHANGED.notify_all()

    def wait_past(self, version: int, changes_mark: str = "", changes_at: int = -1) -> None:
        """Return once the version is past version, or, for a page that names the changes it drew (``changes_mark``),
        once other files are changed, or, for one that names the change log's position it drew the formats' standing at
        (``changes_at``), once the log moved past it: at once when it already is, else as soon as a change raises it, else
        after GUIDANCE_WAIT_SECONDS with it unchanged. A version below the one asked about waits too, so a chat bar that
        drew a selection past its session's, as after a session switch, reads again only as often as one that is up to
        date, never in a tight loop, and takes the lower answer when the wait ends. The thread holds no interpreter while
        it waits, so the time counts as waiting (*ThreadWaits*), not as running Python."""
        deadline = time.monotonic() + GUIDANCE_WAIT_SECONDS
        while self._on_disk() <= version and (not changes_mark or changes_mark == self.changes_mark) and (changes_at < 0 or self.changes_at <= changes_at) and time.monotonic() < deadline:
            # Woken at once by a change this server makes; a change another process writes is seen within a check.
            with THREAD_WAITS.waiting(), _GUIDANCE_CHANGED:
                _GUIDANCE_CHANGED.wait(min(GUIDANCE_CHECK_SECONDS, max(0.0, deadline - time.monotonic())))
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
    def _outputs(self) -> list[Practice]:
        return list(self._session.practices.every)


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
        output = next((practice for practice in self._session.practices.every if practice.name == self._practice), None)
        if output is None:
            return []
        guidance = self._session.guidance
        covered = guidance.covered
        listing = guidance.listing([each.slug for each in covered])
        fidelities = [each for each in covered if each.practice_guidance.key == self._practice and (not fidelity or each.name == fidelity)]
        entries = (listing.of_fidelity(each.slug, entry) for each in fidelities for entries in output.of_fidelity(each).written.files_to_review().values() for entry in entries)
        return list(dict.fromkeys(entry.path for entry in entries if entry.exists and entry.is_listed))

