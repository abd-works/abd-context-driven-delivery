"""The markdown document a render writes over, which keeps the words a drawing does not hold.

A drawn bounded-context map or domain model holds the contexts, the aggregates, their members and classes, and an arrow
for each integration and each call to another aggregate. It holds none of the document's prose: the sentence under a
heading, a note, an invariant, the fields of an integration, the events, a call inside an aggregate. The Render action
hands the markdown adapter the file as it is before the render (`RenderedFile.previous`), or, with no file there, the
document the drawing keeps hidden (`KeepsDocumentInDrawing`), and the adapter asks that
file, read as the map it was, to give those words to everything still on the map: the node carrying the same identity,
whatever the drawing names it, else the node at the same place under the same parent, which takes the file's identity (``SameNodes``). What the drawing
does hold is the drawing's: a context, a class, a member or an arrow removed from it stays removed.
"""

from __future__ import annotations

from cdd_guidance.practices.ddd.model.nodes import Aggregate, BoundedContext, BoundedContextMap, Integration
from harness.graph.same_nodes import SameNodes, tree_places


class ReplacedDocument:
    """The markdown file a render replaces, read as the map it was, and the map a drawing was read into, which takes
    the replaced file's words."""

    def __init__(self, replaced: BoundedContextMap, read: BoundedContextMap) -> None:
        self._replaced = replaced
        self._read = read
        # The card each class of the replaced file is drawn inside, by the class's name: each repository is drawn
        # inside its root's card, so an arrow to the repository reaches the root's card.
        self.drawn_in = {
            card.name: aggregate.root_card.name
            for aggregate in replaced.every_aggregate if aggregate.root_card is not None
            for card in aggregate.classes if card.is_repository and card is not aggregate.root_card
        }

    def give_its_words(self) -> None:
        """Give the map read from the drawing what the replaced file writes round its title, and each context still on
        it the words of the file's context it writes again (``SameNodes``)."""
        read, replaced = self._read, self._replaced
        read.title = read.title or replaced.title
        read.opening = read.opening or list(replaced.opening)
        read.description = read.description or list(replaced.description)
        read.rules_between_contexts = read.rules_between_contexts or replaced.rules_between_contexts
        contexts, places = tree_places(replaced.contexts, lambda context: context.contexts)
        held = SameNodes(contexts, places)
        for context, place in zip(*tree_places(read.contexts, lambda context: context.contexts)):
            if (was := held.of(context, place)) is not None:
                self._give_context(was, context)

    def _give_context(self, was: BoundedContext, context: BoundedContext) -> None:
        """The context's sentence, notes, module, and group notes, then each of its aggregates' words."""
        context.take_words_from(was)
        held = SameNodes(was.aggregates)
        for place, aggregate in enumerate(context.aggregates):
            if (earlier := held.of(aggregate, place)) is not None:
                _ReplacedAggregate(self, earlier, aggregate).give_its_words()

    def same_target(self, was: Integration, drawn: Integration) -> bool:
        """Whether an integration the replaced file writes is the one an arrow of the drawing was read as: both reach
        the same aggregate, and the same class of it when the arrow names one."""
        reached, arrow_reaches = self._replaced.aggregate_reached_by(was), self._read.aggregate_reached_by(drawn)
        if reached is None or arrow_reaches is None:
            return False
        same_aggregate = (reached.parent.name, reached.name) == (arrow_reaches.parent.name, arrow_reaches.name)
        return same_aggregate and (not drawn.entity or not was.entity or drawn.entity == was.entity)

    def draws_no_arrow(self, was: Integration) -> bool:
        """Whether an integration the replaced file writes reaches no aggregate on the map, so no drawing shows it."""
        return self._replaced.aggregate_reached_by(was) is None


class _ReplacedAggregate:
    """One aggregate of the replaced file and the aggregate read from the drawing that writes it again."""

    def __init__(self, document: ReplacedDocument, was: Aggregate, aggregate: Aggregate) -> None:
        self._document = document
        self._was = was
        self._aggregate = aggregate

    def give_its_words(self) -> None:
        """The aggregate's own words, its root's and its cards' (``Aggregate.take_words_from``), then the
        integrations the replaced file writes to the targets its arrows still reach."""
        self._aggregate.take_words_from(self._was, self._document.drawn_in)
        self._aggregate.integrations = self._integrations()

    def _integrations(self) -> list[Integration]:
        """Each arrow read from the drawing as the integrations the replaced file writes to the same target, with every
        field, under the pattern the arrow is labelled with now; an arrow the file has no integration for as it was
        read; then the file's integrations no drawing shows an arrow for."""
        kept: list[Integration] = []
        for drawn in self._aggregate.integrations:
            written = [item for item in self._was.integrations if self._document.same_target(item, drawn) and item not in kept]
            for item in written[:1]:
                item.pattern = drawn.pattern or item.pattern
            kept.extend(written or [drawn])
        return kept + [item for item in self._was.integrations if self._document.draws_no_arrow(item)]
