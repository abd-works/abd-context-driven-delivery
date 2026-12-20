"""Each format of each fidelity in a session, and the formats of the session grouped by name over the fidelities it
covers, with the one master format a person made."""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable

from harness.agent_tools import agent_tool, agent_toolset
from harness.agent_tools.agent_tools import noSessionLog, tool_subject
from harness.agent_tools.tool_call import ToolCall
from harness.installation.data_class import data_field, identity, language_adapter
from harness.graph.change_log import FidelityFormat, FormatState
from harness.markdown import format as markdown_format
from harness.mcp.mcp_annotations import long_call, mcp

if TYPE_CHECKING:
    from harness.guidance.practice import Fidelity
    from space.session.session import Session
    from space.session.session_record import SessionFields


class Format:
    """One format of one fidelity in a session, such as the markdown of the scenarios or the diagram of the story map,
    named as its chip is: the formats of the fidelity's own that name stands for (a diagram's draw.io file and its
    Claude Whiteboard board together), whether they are chosen, how far they have written, and whether the fidelity's
    other formats are drawn from it."""

    def __init__(self, fidelity: Fidelity, name: str) -> None:
        self._fidelity = fidelity
        self._name = name

    @property
    @data_field
    def name(self) -> str:
        """The format as its chip names it, such as markdown, code or diagram."""
        return self._name

    @property
    @data_field
    def fidelity(self) -> str:
        """The slug of the fidelity it is a format of, such as stories-story-map."""
        return self._fidelity.fidelity.slug

    @property
    def of(self) -> Fidelity:
        """The fidelity it is a format of, as the session has it."""
        return self._fidelity

    @property
    def names(self) -> list[str]:
        """The formats the fidelity writes that this one stands for, such as drawio and claude_artifact for a diagram."""
        return [name for name in self._fidelity.offered_formats if markdown_format.Format(name).group == self._name]

    @property
    def chosen(self) -> list[str]:
        """The formats of it chosen for the fidelity, in the order chosen."""
        names = self.names
        return [name for name in self._fidelity.chosen_formats if name in names]

    @property
    @data_field
    def enabled(self) -> bool:
        """Whether it is chosen for the fidelity: every format of a diagram it writes, the draw.io file and the Claude
        Whiteboard board, else any of its formats."""
        names, chosen = self.names, self.chosen
        if names and markdown_format.Format(names[0]).is_written_with_its_group:
            return all(name in chosen for name in names)
        return bool(chosen)

    @property
    def wanted(self) -> list[str]:
        """What enabling it chooses: every format of a diagram the fidelity writes; for any other the formats the project
        switches on for the fidelity in it, else the fidelity's own format when it is one of them, else the first."""
        names = self.names
        if names and markdown_format.Format(names[0]).is_written_with_its_group:
            return names
        defaults = [name for name in self._fidelity.switched_on if name in names]
        own = self._fidelity.fidelity.own_format.name
        return defaults or [own if own in names else names[0]]

    @property
    @data_field
    def used(self) -> list[str]:
        """The formats the fidelity uses of it: those chosen, else those enabling it would choose. What an action sends
        while its chip is on."""
        return self.chosen or self.wanted

    @property
    @data_field
    def master(self) -> bool:
        """Whether the fidelity's other formats are drawn from this one (*Fidelity.leading_format*)."""
        return self._fidelity.leading_format == self._name

    @property
    @data_field
    def behind(self) -> int:
        """How many changes of the change log it has not written: as many as its format furthest behind, switched on or
        off, since every fidelity of a practice writes the same changes."""
        return max((state.behind for state in self._standings), default=0)

    @property
    @data_field
    def failure(self) -> str:
        """Why its last write failed, such as a file changed by hand that the waiting edit cannot be written over; empty
        when none failed."""
        return next((state.failure for state in self._standings if state.failure), "")

    @property
    def _standings(self) -> list[FormatState]:
        """Where each of its formats stands against the change log: from the graph, with the files that wait to be
        written, once it is made; from the log alone before, never making the graph."""
        session = self._fidelity.practice.session
        graph = session.session_graph.made
        chosen = self._fidelity.chosen_formats
        written = [(FidelityFormat.of(self._fidelity.fidelity, name), name in chosen) for name in self.names]
        if graph is None:
            return [session.session_graph.changes.state_of(each, active) for each, active in written]
        return [graph.format_state(each, active) for each, active in written]

    def enable(self, is_enabled: bool) -> Format:
        """Choose every format of it the fidelity would use, or leave out every one chosen, in one change, so a refusal
        leaves each as it was; leaving out the fidelity's last format is refused (*LastFormatLeftOut*)."""
        self._fidelity.choose_formats(self.wanted if is_enabled else self.chosen, is_enabled)
        return self


class UnknownFormatError(LookupError):
    """A format was named that no fidelity the session covers writes, such as drawio, which the diagram chip stands
    for."""

    def __init__(self, name: str, offered: list[str]) -> None:
        super().__init__(f"the session offers no format {name!r}: it offers {', '.join(offered) or 'none'}")
        self.name = name
        self.offered = offered


@identity("session_file")
@language_adapter(language="typescript")
@agent_toolset
class Formats:
    """The formats of the session, grouped by name over the fidelities its stages and practices cover:
    ``session.formats["markdown"]`` is the markdown *Format* of every covered fidelity offering it. Its chip is on as a
    person last pressed it, else while every one of those is enabled. It keeps the one master a person made for the
    whole session, which every fidelity draws from in place of its own default (*Fidelity.leading_format*)."""

    def __init__(self, session: Session) -> None:
        self._session = session

    @classmethod
    @tool_subject
    def load(cls, session: str, *, call: ToolCall) -> Formats:
        """The formats of the session whose session.json is session, a path from the project the call names."""
        return call.session_named(session).formats

    @property
    @data_field
    def session_file(self) -> str:
        """Its session's session.json as a path from the project."""
        return self._session.session_file_from_project

    @property
    @data_field
    def every(self) -> list[Format]:
        """Every format of every covered fidelity, fidelity by fidelity in stage order."""
        return [format for fidelity in self._covered for format in fidelity.formats]

    def __getitem__(self, name: str) -> list[Format]:
        """The format called name of every covered fidelity offering it; none when none offers it."""
        return [format for format in self.every if format.name == name]

    @property
    @data_field
    def names(self) -> list[str]:
        """The name of each format the covered fidelities offer, each once, in the order an action bar offers them:
        one chip each."""
        return self._names_of(self.every)

    @property
    @data_field
    def enabled(self) -> list[str]:
        """The names whose chip is on: as a person last pressed it, else while every covered fidelity offering it has it
        enabled. A fidelity that cannot follow a press keeps its formats, so the chip, not the fidelities, says what is
        on."""
        return self._enabled_among(self.every, self._chips)

    @property
    @data_field
    def master(self) -> str:
        """The format a person made the master of the whole session, the one every fidelity offering it draws its other
        formats from; none while nobody made one, when each fidelity draws from its own default."""
        return self._session.record.fields.guidance.master_format

    @property
    @data_field
    def leading(self) -> list[str]:
        """The names on whose formats every covered fidelity offering them draws its others from (*Format.master*): the
        master a person made, or, while none is, a default every such fidelity shares, such as the diagram with
        Discovery alone in view. What a chip shows as Master; none while the fidelities in view draw from different
        ones."""
        every = self.every
        return [name for name in self.enabled if all(format.master for format in every if format.name == name)]

    @property
    def shown(self) -> list[str]:
        """The names whose files and nodes every page shows, once a person pressed a chip off: the others offered.
        Empty, so every format shows, until then and while no chip is left on. A fidelity that could not follow a press
        keeps its formats, so a page reads this and not what the fidelities chose."""
        names = self.names
        shown = [name for name in names if self._chips.get(name) is not False]
        return shown if len(shown) < len(names) else []

    def sent(self, fidelities: list[Fidelity] | None = None) -> list[str]:
        """The formats an action sends: those each fidelity uses of a format whose chip is on, each once. With no
        fidelities given, the covered ones with the chips as a person pressed them; with fidelities, theirs, on while
        each of them has it enabled."""
        formats = self.every if fidelities is None else [format for fidelity in fidelities for format in fidelity.formats]
        on = self._enabled_among(formats, self._chips if fidelities is None else {})
        return list(dict.fromkeys(name for format in formats if format.name in on for name in format.used))

    @mcp
    @agent_tool
    @noSessionLog
    def enable(self, name: str, is_enabled: bool) -> Formats:
        """Turn the chip called name on beside those on, or off: each covered fidelity offering it enables or leaves out
        its format of that name, in one write of session.json, raising the guidance version once. A chip turned on while
        a pane other than the File Explorer is the parent (*PaneLayout.chooses_one_format*) takes the place of the others,
        whichever page it was pressed on. A fidelity it would leave no format keeps those it has, while the others follow.
        A name no covered fidelity offers is refused (*UnknownFormatError*)."""
        self._refuse_unknown(name)
        alone = self._session.chooses_one_format

        def chosen() -> list[str]:
            on = [each for each in self.enabled if each != name]
            return ([] if alone else on) + [name] if is_enabled else on

        self._choose_while_held(chosen, f"format {name} {'enabled' if is_enabled else 'left out'}")
        return self

    @mcp
    @agent_tool
    @noSessionLog
    def make_master(self, name: str) -> Formats:
        """Make the format called name the master of the whole session, enabling it when it was left out: every other
        format's master is set off, and every fidelity offering it draws its other formats from it."""
        self._refuse_unknown(name)
        self._choose_while_held(lambda: list(dict.fromkeys([*self.enabled, name])), f"format {name} made the master", master=name)
        return self

    def choose(self, names: list[str]) -> Formats:
        """Turn exactly the chips called names on and every other off, in one write of session.json."""
        self._choose_while_held(lambda: list(names), f"formats {names} chosen")
        return self

    @long_call
    @mcp
    @agent_tool
    @noSessionLog
    def synch(self, name: str, call: ToolCall | None = None) -> Formats:
        """Write every change the format called name, such as markdown or diagram, has not written, as a press on its
        chip's count asks: a chip off is turned on first, as enable does, since only a format switched on writes; then
        the graph writes what each format switched on has not (graph.synch), and every page hears how far each now
        stands. A file changed by hand that a waiting edit cannot be written over keeps the format failed, saying why."""
        self._refuse_unknown(name)
        if name not in self.enabled:
            self.enable(name, True)
        self._session.session_graph.graph.synch(call)
        self._session.guidance_version.changed()
        return self

    @property
    def leading_told(self) -> list[str]:
        """The stage:group pairs, such as `Discovery:diagram`, the person was told format alignment draws from."""
        return self._session.record.fields.guidance.leading_told

    def told_once(self, text: str, told: list[str]) -> str:
        """text, kept as told with the stage:group pairs told, so the person hears it once; none for no text."""
        if text:
            self._session.record.update(lambda fields: setattr(fields.guidance, "leading_told", told), "told which stages are drawn from another format")
        return text

    def _refuse_unknown(self, name: str) -> None:
        names = self.names
        if name not in names:
            raise UnknownFormatError(name, names)

    def _choose_while_held(self, choice: Callable[[], list[str]], said: str, master: str | None = None) -> None:
        """Turn on the chips choice answers and every other off, worked out from session.json as the held change reads
        it, never from a read before, in one write that raises the version once. The chips pressed are recorded first
        and always (issue #146): they are what the chat bar shows and what the play button runs on. Each fidelity's
        formats follow after, and when that fails it is logged in session.err and leaves them as they were, never the
        press undone."""
        not_followed: list[BaseException] = []

        def selected(fields: SessionFields) -> None:
            # Read again from the file the change holds: another press may have written since this answer last read it.
            self._session.record.read_again()
            names = choice()
            every = {name: self[name] for name in self.names}
            # What was on before this press, read before the chips are written.
            before = self.enabled
            fields.guidance.chips = {**fields.guidance.chips, **{name: name in names for name in every}}
            self._keep_drawn_from(fields, master is not None)
            self._keep_master(fields, names, master)
            try:
                chosen = self._chosen_by_fidelity(every, before, names)
                self._followed_in_log(every, chosen)
            except Exception as failure:  # noqa: BLE001 - a fidelity's formats never stop the press; the failure is logged
                not_followed.append(failure)
                return
            for (practice, fidelity), formats in chosen.items():
                fields.practice(practice).fidelity(fidelity).formats = formats

        self._session.record.update(selected, said)
        for failure in not_followed:
            self._session.log.by(None).failure(failure, tool="session.formats")
        self._session.guidance_version.changed()

    def _keep_drawn_from(self, fields: SessionFields, is_master_made: bool) -> None:
        """Keep, for each covered fidelity whose formats format alignment compares (``Fidelity.is_compared``, the one
        test Align keeps a master by), the format it is drawn from before another is made the master, so it is drawn
        from the new master at the next alignment; and let go of a master kept for a fidelity whose formats are compared
        nowhere, as a session an older CDD saved can keep one, so a format chosen or made the master later is compared
        with what it holds, never drawn over it. Both are decided before this press changes any fidelity's formats."""
        for fidelity in self._covered:
            kept = fields.practice(fidelity.practice.name).fidelity(fidelity.name)
            if not (kept.drawn_from or is_master_made):
                continue
            if not fidelity.is_compared:
                if kept.drawn_from:
                    kept.drawn_from = ""
            elif is_master_made and not kept.drawn_from:
                kept.drawn_from = fidelity.leading_format

    def _keep_master(self, fields: SessionFields, names: list[str], master: str | None) -> None:
        """Make master the master, when one is given, and let go of the master a person made once it is left out, so
        turned on again it is not the master until made so again."""
        made = fields.guidance.master_format if master is None else master
        fields.guidance.master_format = made if made in names else ""

    def _followed_in_log(self, every: dict[str, list[Format]], chosen: dict[tuple[str, str], list[str]]) -> None:
        """Have the change log follow the formats each fidelity is about to keep chosen (chosen, by its practice and
        name), as its own toggle has it follow them (``Fidelity.follow_in_log``), before the session says so."""
        offering = {(format.of.practice.name, format.of.name): format.of for formats in every.values() for format in formats}
        for key, formats in chosen.items():
            now = offering[key].chosen_formats
            offering[key].follow_in_log([name for name in formats if name not in now], [name for name in now if name not in formats])

    def _chosen_by_fidelity(self, every: dict[str, list[Format]], before: list[str], names: list[str]) -> dict[tuple[str, str], list[str]]:
        """The formats each fidelity offering a chip keeps chosen once exactly the chips called names are on, by its
        practice and name: a chip turned on adds what each fidelity would use of it, one turned off takes away what each
        chose of it, against the chips on before (before). A fidelity always writes in at least one format (pip-4), so one that would be left none keeps those
        it has, while every other follows (issue #146)."""
        chosen: dict[tuple[str, str], list[str]] = {}
        for name, formats in every.items():
            is_enabled = name in names
            if (name in before) == is_enabled:
                continue
            for format in formats:
                key = (format.of.practice.name, format.of.name)
                kept = chosen.get(key, list(format.of.chosen_formats))
                followed = [each for each in kept if each not in format.names] + (format.wanted if is_enabled else [])
                chosen[key] = followed or kept
        return chosen

    def _enabled_among(self, formats: list[Format], chips: dict[str, bool]) -> list[str]:
        """The names among formats whose chip is on: as chips last pressed it, else while every one of that name is
        enabled."""
        return [name for name in self._names_of(formats) if chips.get(name, all(format.enabled for format in formats if format.name == name))]

    def _names_of(self, formats: list[Format]) -> list[str]:
        named = dict.fromkeys(format.name for format in formats)
        return sorted(named, key=lambda name: markdown_format.Format(name).group_order)

    @property
    def _covered(self) -> list[Fidelity]:
        """The fidelities the session's stages and practices cover, as the session has them."""
        return [fidelity.session_output for fidelity in self._session.stages.covered]

    @property
    def _chips(self) -> dict[str, bool]:
        """Each chip pressed, on or off as last pressed, by its name."""
        return self._session.record.fields.guidance.chips
