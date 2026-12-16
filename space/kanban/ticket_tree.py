"""Where a ticket sits among its parent and its children, and the failures a change to that tree refuses with."""

from __future__ import annotations

from typing import TYPE_CHECKING

from space.kanban.board import Stage

if TYPE_CHECKING:
    from space.kanban.ticket import Ticket


class ParentMovesWithChildrenError(ValueError):
    """Raised when a person moves a ticket that has children: a parent takes the stage of its child furthest back."""

    def __init__(self, ticket: str) -> None:
        super().__init__(f"{ticket} has child tickets; a parent moves only with its children")


class NotAChildError(ValueError):
    """Raised when a ticket with no parent is pulled out of one."""

    def __init__(self, ticket: str) -> None:
        super().__init__(f"{ticket} has no parent to be pulled out of")


class ParentLoopError(ValueError):
    """Raised when a ticket would become its own parent, or a child of one of its own children."""

    def __init__(self, ticket: str, parent: str) -> None:
        super().__init__(f"{parent} cannot be the parent of {ticket}: it is {ticket} or one of its children")


class ClosedTicketTakesNoChildError(ValueError):
    """Raised when a closed ticket would take a child: an open child under a closed parent would show twice, as a card
    of its own and inside the closed card in Complete."""

    def __init__(self, ticket: str) -> None:
        super().__init__(f"{ticket} is closed, so it takes no child ticket; reopen it first")


class TicketTree:
    """*TicketTree* is where one ticket sits among the tickets its session names as parent and child: its ancestors,
    the tickets it may become a child of, whether it shows stacked inside its parent's card, and the stage of its child
    furthest back. The changes a person makes to the tree are the ticket's own tools (*TicketTreeTools*)."""

    def __init__(self, ticket: Ticket) -> None:
        self._ticket = ticket

    @property
    def is_stacked(self) -> bool:
        """Whether it shows inside its parent's card rather than as a card of its own: an open child, not pulled out, of
        an open parent."""
        ticket = self._ticket
        if ticket.is_pulled_out or ticket.is_closed:
            return False
        parent = ticket.parent
        return parent is not None and not parent.is_closed

    @property
    def parent_choices(self) -> list[str]:
        """The tickets a person can drop it on to make it their child: any open one on the board but its own parent,
        itself, and the tickets under it, which would make a loop."""
        ticket = self._ticket
        if ticket.is_main:
            return []
        # By name: its parent is a ticket of its own, never one of the board's ticket objects.
        parent_name = ticket.parent.name if ticket.parent is not None else None
        hierarchy = ticket.session.hierarchy
        return [other.name for other in ticket.board.tickets if other.name != parent_name and not other.is_closed and hierarchy.can_take_parent(other.session)]

    @property
    def furthest_back_child_stage(self) -> Stage | None:
        """The stage of its child furthest back on the board; none while no child of it is on a stage."""
        stages = self._ticket.board.stages
        staged = [column for column in (child.column for child in self._ticket.children) if isinstance(column, Stage)]
        return min(staged, key=stages.index) if staged else None

    @property
    def open_family(self) -> list[Ticket]:
        """Each open child of the ticket and each open child of theirs, its own children before it: the tickets a drag of
        the ticket may take with it. A closed child is left out with its children, which stay where they are."""
        family: list[Ticket] = []
        for child in self._ticket.children:
            if child.is_closed:
                continue
            family.extend(child.tree.open_family)
            family.append(child)
        return family

    @property
    def waits_for_children(self) -> bool:
        """Whether a child of it is still open: a parent moves only with its children, so it closes only after them."""
        return any(not child.is_closed for child in self._ticket.children)

    def refuse_closing_before_children(self) -> None:
        """A parent closes only once its children have, so every way of closing it, a close or a drop above a closed
        card, is refused while one is open."""
        if self.waits_for_children:
            raise ParentMovesWithChildrenError(self._ticket.name)

    def refuse_a_new_child(self) -> None:
        """A closed ticket takes no child, so every way of giving it one, adding a child, choosing it as a parent, or
        starting a backlog item under it, is refused before anything changes."""
        if self._ticket.is_closed:
            raise ClosedTicketTakesNoChildError(self._ticket.name)

    def refuse_moving_a_parent(self) -> None:
        """A parent moves only with its children, so a person cannot move it on its own."""
        if self._ticket.children:
            raise ParentMovesWithChildrenError(self._ticket.name)
