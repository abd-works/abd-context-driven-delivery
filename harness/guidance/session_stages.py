"""The stages of the CDD approach as one session has them: each enabled or not, and the fidelities of the session's
practices each groups. The chat bar's stage buttons and the guidance panel's stage toggles each press one *SessionStage*."""
from __future__ import annotations

from typing import TYPE_CHECKING, Callable, ClassVar

from harness.agent_tools import agent_tool, agent_toolset
from harness.agent_tools.agent_tools import noSessionLog, tool_subject
from harness.agent_tools.tool_call import ToolCall
from harness.guidance.action_catalogue import ACTION_CATALOGUE
from harness.guidance.stages import STAGES, ApproachStage
from harness.installation.data_class import data_field, identity, language_adapter
from harness.markdown import format as markdown_format
from harness.mcp.mcp_annotations import mcp
from harness.process.answer_reads import HeldForAnswer

if TYPE_CHECKING:
    from harness.guidance.formats import Format
    from harness.guidance.guidance import FidelityGuidance
    from harness.guidance.practice import Fidelity, Practice
    from space.session.session import Session


class UnknownStageError(LookupError):
    """A press named a stage the approach does not have, such as Discovery (a stage is named as a fidelity's **Stage:**
    names it, discovery)."""

    def __init__(self, name: str) -> None:
        super().__init__(f"no stage {name!r}: the stages are {', '.join(STAGES.names)}")
        self.name = name


class Stages:
    """The stages of the CDD approach in one session, in the approach's order: each a grouping of the session's
    practices' fidelities at that stage, enabled or not. Before anyone chose stages, the stage the session's ticket stands
    in is the one enabled; the fidelities covered are those of the stages enabled, every stage's while none is."""

    # The stage the session's ticket stands in, which the board keeps and registers how to read
    # (``start_on_ticket_stage_with``). None registered, as in a process that loads no board, there is no such stage.
    _ticket_stage: ClassVar[Callable[[Session], str]] = staticmethod(lambda session: "")

    def __init__(self, session: Session) -> None:
        self._session = session
        # The ticket's stage, read once for each answer: reading it reads the board.
        self._ticket_stage_read: HeldForAnswer[str] = HeldForAnswer()
        self._stages = [SessionStage(self, approach) for approach in STAGES]

    @classmethod
    def start_on_ticket_stage_with(cls, stage_of: Callable[[Session], str]) -> None:
        """Have every session's stages read the stage its ticket stands in through stage_of, such as `Discovery`."""
        cls._ticket_stage = staticmethod(stage_of)

    @property
    def session(self) -> Session:
        return self._session

    @property
    @data_field
    def every(self) -> list[SessionStage]:
        return list(self._stages)

    def __getitem__(self, name: str) -> SessionStage:
        """The stage a fidelity's **Stage:** names, such as discovery; refused for a name that is no stage."""
        found = next((stage for stage in self._stages if stage.name == name), None)
        if found is None:
            raise UnknownStageError(name)
        return found

    @property
    @data_field
    def is_chosen(self) -> bool:
        """Whether stages were ever chosen for the session, none included: before that, the stage the session's ticket
        is in shows enabled."""
        return self._session.record.fields.guidance.stages is not None

    @property
    def enabled(self) -> list[str]:
        """The names of the stages enabled; before anyone chose, the one the session's ticket stands in, when it stands
        in one."""
        saved = self._session.record.fields.guidance.stages
        if saved is not None:
            return list(saved)
        stage = STAGES.of(self._ticket_stage_read.get(self._session.answer, lambda: self._ticket_stage(self._session)).lower())
        return [stage.name] if stage is not None else []

    @property
    @data_field
    def covered_titles(self) -> list[str]:
        """The titles of the stages covered, in the board's order: those enabled, every stage while none is, as the chat
        bar heads its dots and the stages whose fidelities it shows."""
        return [stage.title for stage in self._covered_stages]

    @property
    def covered(self) -> list[FidelityGuidance]:
        """The fidelities of the practices on (every practice while none is) at the stages covered, in stage order: what
        the dots stand for, what an action runs on, and whose files a page lists."""
        return self.fidelities_at([stage.name for stage in self._covered_stages])

    @property
    def of_practices(self) -> list[FidelityGuidance]:
        """The fidelities of the practices on at every stage: those a page's link may list before anyone chose stages,
        when only a practice turned off narrows what it names."""
        return self.fidelities_at(list(STAGES.names))

    def fidelities_at(self, stages: list[str]) -> list[FidelityGuidance]:
        """The fidelities of the practices on (every practice while none is) at stages, in stage order."""
        practices = self.practices_on
        return [fidelity for stage in STAGES if stage.name in stages for practice in practices for fidelity in practice.guidance.fidelities.entries.values() if fidelity.stage == stage.name]

    def formats_of(self, slug: str) -> list[Format]:
        """The formats the fidelity called slug writes, of a practice on in any stage, each enabled or not for that
        fidelity alone in the session: what a page lists its files in, as its own chips show, whatever the stage's other
        fidelities chose. None for a fidelity of no practice on."""
        return [format for fidelity in self.of_practices if fidelity.slug == slug for format in fidelity.session_output.formats]

    def formats_declaring(self, slug: str, path: str) -> list[str]:
        """The formats the fidelity called slug, of a practice on in any stage, declares path in, by name, as its outputs
        name them: a UX mockup's ``canvas.json`` is its ``claude_artifact``, which its extension calls json, so a page
        lists it under the diagram chip. None for a path it declares in no format, or one only an output named for what
        it holds names, such as the story map's ``thin_slice``, whose files are in the format their extension names."""
        return [
            label for fidelity in self.of_practices if fidelity.slug == slug
            for label in fidelity.outputs if markdown_format.Format(label).is_offered and fidelity.declared.includes(path, label)
        ]

    @property
    @data_field
    def commands(self) -> dict[str, str]:
        """The command a chat runs for each action on the fidelities covered, with the formats whose chips are on for an
        action that takes them: what the play button runs."""
        return self.commands_on(self.covered, is_pressed=True)

    def commands_on(self, fidelities: list[FidelityGuidance], is_pressed: bool = False) -> dict[str, str]:
        """The command that runs each action on a fidelity on fidelities in this session, one command for them all so
        the chat works on them in one turn. Each names the session, because the chat that runs it can have another
        session open; an action that takes formats names the formats chosen for them in the session (``format=``), and
        any other works in the format each fidelity keeps. is_pressed, for the covered fidelities, has the chat bar's
        chips as last pressed decide which formats are on (*Formats.sent*); without it, the formats each fidelity keeps
        do."""
        named = " ".join(fidelity.slug for fidelity in fidelities)
        session = self._session.session_file_from_project
        formats = self._session.formats.sent(None if is_pressed else [fidelity.session_output for fidelity in fidelities])
        taking = {action.name for action in ACTION_CATALOGUE.taking_formats}
        chosen = f" format={','.join(formats)}" if formats else ""
        return {
            action.name: f"/actions-{action.name} {named} session={session}{chosen if action.name in taking else ''}"
            for action in ACTION_CATALOGUE.on_fidelities
        }

    def choose(self, choice: Callable[[], list[str]], said: str) -> None:
        """Enable exactly the stages choice names, in one write of session.json, raising the guidance version once.
        choice is worked out from session.json as the held change reads it, never from a read before, so a press another
        chat or page makes at the same moment is kept beside this one."""
        def chosen(fields) -> None:
            # Read again from the file the change holds: another press may have written since this answer last read it.
            self._session.record.read_again()
            names = choice()
            fields.guidance.stages = [stage for stage in STAGES.names if stage in names]

        self._session.record.update(chosen, said)
        self._session.guidance_version.changed()

    @property
    def _covered_stages(self) -> list[ApproachStage]:
        enabled = self.enabled
        return [stage for stage in STAGES if not enabled or stage.name in enabled]

    @property
    def practices_on(self) -> list[Practice]:
        """The practices the session works on; every practice while none is."""
        every = list(self._session.practices.every)
        return [practice for practice in every if practice.enabled] or every


@identity("session_file", "name")
@language_adapter(language="typescript")
@agent_toolset
class SessionStage:
    """One stage of the CDD approach in a session, such as Discovery: whether it is enabled, and the fidelities of the
    session's practices at it. It is named apart from the board's *Stage*, the column of a stage, so its toolset is
    session-stage and the language adapters, which know each toolset by its class's name, write it beside that one."""

    def __init__(self, stages: Stages, approach: ApproachStage) -> None:
        self._stages = stages
        self._approach = approach

    @classmethod
    @tool_subject
    def load(cls, session: str, stage: str, *, call: ToolCall) -> SessionStage:
        """The stage called stage, such as discovery, in the session whose session.json is session, a path from the
        project the call names."""
        return call.session_named(session).stages[stage]

    @property
    @data_field
    def session_file(self) -> str:
        """Its session's session.json as a path from the project, which names the session this stage is in."""
        return self._stages.session.session_file_from_project

    @property
    @data_field
    def name(self) -> str:
        """The stage as a fidelity's **Stage:** names it, such as `discovery`."""
        return self._approach.name

    @property
    @data_field
    def title(self) -> str:
        """The stage as a board heads its column, such as `Discovery`."""
        return self._approach.title

    @property
    @data_field
    def enabled(self) -> bool:
        return self.name in self._stages.enabled

    @property
    def fidelities(self) -> list[Fidelity]:
        """The fidelities of the session's practices on (every practice while none is) at this stage, as the session has
        them."""
        return [practice.of_fidelity(fidelity) for practice in self._stages.practices_on for fidelity in practice.guidance.fidelities.entries.values() if fidelity.stage == self.name]

    @mcp
    @agent_tool
    @noSessionLog
    def enable(self, is_enabled: bool) -> SessionStage:
        """Enable this stage beside those enabled, or no longer, saved in its session's session.json, raising the
        guidance version once; before anyone chose stages, beside the stage the session's ticket stands in. The stages
        enabled are read while session.json is held, so a press another chat or page makes at the same moment is kept
        beside this one."""
        def chosen() -> list[str]:
            others = [name for name in self._stages.enabled if name != self.name]
            return [*others, self.name] if is_enabled else others

        self._stages.choose(chosen, f"stage {self.name} {'enabled' if is_enabled else 'left out'}")
        return self
