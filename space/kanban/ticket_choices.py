"""What a ticket offers a person to look at and choose on its action bars and panels: its fidelities' files, the files
under its session's folder, the format chips, and the pattern overlays."""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable

from harness.agent_tools.agent_tools import agent_tool, noSessionLog
from harness.annotations.annotation import hosted_only
from harness.mcp.mcp_annotations import idempotent, long_call, mcp
from space.kanban.format_choice import FormatChoice
from space.kanban.overlay_choice import OverlayChoice
from space.session.files.file_manager import FileEntry

if TYPE_CHECKING:
    from space.kanban.ticket import TicketWork
    from space.session import Session


class FormatNotOfferedError(ValueError):
    """A chip label the fidelities an action bar acts on do not offer, so there is no chip to turn on or off."""

    def __init__(self, label: str, fidelities: list[str], chips: list[FormatChoice]) -> None:
        offered = ", ".join(chip.label for chip in chips) or "no format"
        super().__init__(f"{', '.join(fidelities)} offers no {label!r} chip: it offers {offered}")


@hosted_only
class TicketChoices:
    """*TicketChoices* are the files and choices a ticket offers its board, published as its tools: each fidelity's files
    and every file under its session's folder, the format chips of an action bar over some of its fidelities, and the
    pattern overlays its session can lay on its graph. Mixed into *Ticket*, whose work and session it reads."""

    work: TicketWork
    session: Session
    forget_reads: Callable[[], None]

    @idempotent
    @mcp
    @agent_tool
    @noSessionLog
    def fidelity_files(self, fidelities: list[str], linked: list[str] | None = None) -> dict[str, dict[str, list[FileEntry]]]:
        """Return the files a person reviews for each of fidelities, slugs such as stories-story-map, on ticket, by slug and then by format, as each fidelity-progress.files answers them: one call for a page listing many fidelities, sharing one look at what the branch changed. Each file says whether a page lists it (is_listed) for the stages, practices and formats the session selected and linked, the fidelities the page's link names (fidelities when none are named), and whether it changed since the last commit (is_in_changes)."""
        listing = self.session.files_filter.listing(fidelities if linked is None else linked)
        return {
            slug: {format: [listing.of_fidelity(slug, entry) for entry in entries] for format, entries in self.work.progress_of(slug).files().items()}
            for slug in fidelities
        }

    @idempotent
    @long_call
    @mcp
    @agent_tool
    @noSessionLog
    def files_under_workpath(self, linked: list[str] | None = None) -> list[FileEntry]:
        """Return every file under the folder ticket's session works in, each with its path from the project, whether the branch changed it, its format, and the fidelities whose files it is (none for a file no fidelity declares), the link a design canvas or a whiteboard is published at, whether a page lists it (is_listed) for the stages, practices and formats the session selected and linked, the fidelities the page's link names, and, once the session has areas, only when one of them holds it, and whether it changed since the last commit (is_in_changes)."""
        files = self.session.session_files
        return files.listed_by(self.session.files_filter.listing(linked or []), files.under_root())

    @mcp
    @agent_tool
    @noSessionLog
    def format_choices(self, fidelities: list[str]) -> list[FormatChoice]:
        """Return the format chips of an action bar on ticket over fidelities, slugs such as stories-story-map: each group of formats they offer, the format each fidelity uses from it, how many offer it and have a file of its own in it already (UX front-end code's views, not the IA and mockup files a person reviews for it), and whether it is chosen for them in the session."""
        read = [(progress.fidelity, progress.fidelity.session_output.written.files()) for progress in (self.work.progress_of(slug) for slug in fidelities)]
        return FormatChoice.offered_by(read)

    @mcp
    @agent_tool
    @noSessionLog
    def choose_formats(self, fidelities: list[str], label: str, is_chosen: bool) -> list[FormatChoice]:
        """Turn the chip label, such as markdown or diagram, on or off for fidelities, slugs such as stories-story-map, on ticket: each fidelity chooses, or leaves out, the formats it uses from that group in the session, every one of a diagram it writes (its drawio file and its whiteboard board), the same choice the Story UI's toggles make; return the chips again. A label no chip has, such as drawio, which the diagram chip stands for, is refused with FormatNotOfferedError naming the labels offered."""
        chips = self.format_choices(fidelities)
        chip = next((chip for chip in chips if chip.label == label), None)
        if chip is None:
            raise FormatNotOfferedError(label, fidelities, chips)
        chip.choose(is_chosen)
        return self.format_choices(fidelities)

    @idempotent
    @mcp
    @agent_tool
    @noSessionLog
    def overlay_choices(self) -> list[OverlayChoice]:
        """Return the pattern overlays a person can choose for ticket's session: every pattern its project works with in name order, each with its icon, its first and last letter, and whether the session overlays it on its graph."""
        chosen = self.session.overlays
        return [OverlayChoice(pattern, pattern in chosen) for pattern in self.session.pattern_overlays([]).names]

    @mcp
    @agent_tool
    def choose_overlays(self, overlays: list[str]) -> list[OverlayChoice]:
        """Overlay the patterns overlays names, such as lern_domain_driven, on ticket's session's graph in place of those chosen before, refusing a name that is no pattern with NotAPatternError; return its overlay choices."""
        self.session.choose_overlays(overlays)
        self.forget_reads()
        return self.overlay_choices()

    @mcp
    @agent_tool
    def toggle_overlay(self, pattern: str) -> list[OverlayChoice]:
        """Overlay pattern, such as lern_domain_driven, on ticket's session's graph beside those chosen, or take it off when it is chosen, as a press on its chip in the guidance panel or the chat bar asks; a name that is no pattern is refused with NotAPatternError; return its overlay choices."""
        chosen = self.session.overlays
        return self.choose_overlays([each for each in chosen if each != pattern] if pattern in chosen else [*chosen, pattern])

    @mcp
    @agent_tool
    def add_overlay_folder(self, folder: str) -> list[OverlayChoice]:
        """Overlay the pattern kept in folder, a folder the person picked, named from the project or absolute, on ticket's session's graph beside those chosen, as the guidance panel's Add folder asks: the pattern is named by the overlay root folder is or lies in, the folder holding practices/. One already chosen stays chosen; a folder that is no pattern of the project is refused with NotAPatternError naming the patterns there are, and nothing changes. Return its overlay choices."""
        pattern = self.session.pattern_overlays([]).root_of(str(self.session.checkout.root / folder)).name
        chosen = self.session.overlays
        return self.overlay_choices() if pattern in chosen else self.choose_overlays([*chosen, pattern])
