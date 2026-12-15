"""The name a domain event may have: a fact in the past tense, such as `OrderPlaced`, which one aggregate of its document
publishes (the rule ``domain-events-past-tense``, card 593fe059c14b)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cdd_guidance.practices.ddd.model.aggregate_parts import AggregateRuleBroken
from harness.annotations.name import Name

if TYPE_CHECKING:
    from harness.graph.graph import Node

# What a verb says once it has happened, where that does not end in `ed`.
_IRREGULAR = frozenset(
    """arisen awoken beaten become begun bent bitten blown born borne bought bound broken brought built burnt caught
    chosen clung come crept dealt done drawn dreamt driven drunk dug eaten fallen felt flown forbidden foregone foreseen
    forgiven forgone forgot forgotten forsaken fought found frozen given gone got gotten ground grown heard held hidden
    hung kept knelt known laid lain learnt left lent lit lost made meant met mistaken mown outgrown overcome overdrawn
    overridden overrun overtaken overthrown paid proven ran rang rebuilt redone redrawn remade repaid resold resent
    retaken rethought rewound rewritten ridden risen run rung sang sank sat sawn seen sent sewn shaken shone shorn shot
    shown shrunk slain slept slid slung smelt sold sought sown spelt spent spilt spoken spoilt sprung spun stolen stood
    strewn stricken striven struck stuck stung sung sunk sworn swept swollen swum swung taken taught thought thrown told
    torn trodden undergone understood undertaken undone unwound upheld went wept withdrawn withheld withstood won
    woken worn wound woven written wrung""".split()
)
# The words ending in `eed` that say something happened; every other, such as `seed` or `need`, says none.
_PAST_IN_EED = frozenset(("agreed", "decreed", "disagreed", "freed", "guaranteed", "refereed"))
# The short past tenses in `ed`, and the words in `ed` that are no verb's past.
_PAST_IN_ED = frozenset(("bled", "bred", "fed", "fled", "led", "misled", "overfed", "sped", "wed"))
_NOT_PAST_IN_ED = frozenset(("bed", "biped", "embed", "hundred", "infrared", "kindred", "moped", "red", "shed", "shred", "sled"))
# The verbs whose past is written as their present: a fact only after what it happened to, as in `PriceSet`.
_PAST_AS_PRESENT = frozenset(
    """beset bet bid broadcast burst bust cast cost cut fit forecast hit hurt input knit let offset output put quit
    read recast reset rid set shed shut slit split spread sublet thrust typeset upset""".split()
)


class EventName:
    """*EventName* is the name edit gives an event that publisher, an aggregate of the graph, publishes or is about
    to."""

    def __init__(self, name: str, publisher: Node, edit: str) -> None:
        self._name = name
        self._publisher = publisher
        self._edit = edit

    def checked(self) -> EventName:
        """This name, refused when it says nothing that happened, or when another aggregate of the same document publishes
        an event called it already, since each aggregate that reacts to it names it alone (*AggregateRuleBroken*)."""
        if not self.tells_a_fact:
            raise AggregateRuleBroken(self._edit, f"{self._name} says nothing that happened, and an event is a fact in the past tense, such as OrderPlaced or PriceSet; name it by what had happened when it is published")
        other = self._other_publisher
        if other is not None:
            raise AggregateRuleBroken(self._edit, f"{other.path} publishes {self._name} already, and one aggregate publishes an event; have {self._publisher.path} react to that one with domain-event.link, move it with domain-event.move_under, or give this one another name")
        return self

    @property
    def tells_a_fact(self) -> bool:
        """Whether a word of the name is a verb in the past tense. One whose past is written as its present counts after
        the first word alone, since `SetPrice` is a command and `PriceSet` a fact."""
        words = Name(self._name).words
        return any(_is_past(word) for word in words) or any(word in _PAST_AS_PRESENT for word in words[1:])

    @property
    def _other_publisher(self) -> Node | None:
        """The other aggregate of the publisher's document that publishes an event of this name; none when none does."""
        reading = self._publisher.practice.reading
        place, called = reading.document_place(self._publisher), Name(self._name).kebab
        for event in reading.in_graph.nodes("DomainEvent"):
            holder = reading.in_graph.edge_index.direct_parent(event)
            if event.local_name != called or holder is None or holder is self._publisher:
                continue
            held = reading.document_place(holder)
            if held is not None and place is not None and held.file == place.file:
                return holder
        return None


def _is_past(word: str) -> bool:
    if word in _IRREGULAR or word in _PAST_IN_ED:
        return True
    if word.endswith("eed"):
        return word in _PAST_IN_EED
    return word.endswith("ed") and len(word) > 3 and word not in _NOT_PAST_IN_ED
