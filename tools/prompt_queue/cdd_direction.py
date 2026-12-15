"""CddDirection — the CDD guidance a queue step uses, kept as fields on the step: its practices, fidelities, formats and
actions, checked against the practices and actions CDD registers."""
from __future__ import annotations

import threading
from typing import Mapping, TypedDict

from harness.guidance.action_catalogue import ACTION_CATALOGUE
from harness.guidance.guidance import FidelityGuidance, PracticeGuidance
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE, PracticeSet, PracticesNotRegistered


class DirectionRecord(TypedDict, total=False):
    """A step's direction as the queue's file keeps it and item.set_steps and item.add_step take it: the practices it
    works in, the fidelities of them it works at, the formats it writes and the actions it runs. A practice is named by
    its slug, name or short name (`stories`, `Clean Engineering`, `CE`); a fidelity by its slug (`stories-scenarios`), or
    by its own name (`scenarios`) among the practices named; an action by its name in the action catalogue."""

    practices: list[str]
    fidelities: list[str]
    formats: list[str]
    actions: list[str]


DIRECTION_PARTS = ("practices", "fidelities", "formats", "actions")


class CddGuidanceUnknown(ValueError):
    """A direction names a practice, fidelity or action CDD does not have: the word refused, what kind of guidance it
    was named as, and what CDD has of that kind where it was looked for."""

    def __init__(self, kind: str, word: str, place: str, known: list[str]) -> None:
        self.kind = kind
        self.word = word
        self.known = known
        super().__init__(f"No {kind} '{word}' in {place}; {place} has: {', '.join(known)}.")


class _HeldPractices:
    """Every registered practice, made once in the process the first time a direction is checked or drawn, and the
    lookups a direction makes in them: a fidelity's stage and its practice's name and colour are the same for every
    queue, so each read only looks them up."""

    def __init__(self) -> None:
        self._practices: PracticeSet | None = None
        self._supplements: list[PracticeGuidance] | None = None
        self._lock = threading.Lock()

    def practices(self) -> PracticeSet:
        with self._lock:
            if self._practices is None:
                self._practices = PRACTICE_CATALOGUE.create_all()
            return self._practices

    def supplements(self) -> list[PracticeGuidance]:
        """Every registered practice supplement, such as TDD, which a step about tests alone names: it has no fidelity
        of its own, so a direction names it as a practice and the fidelity it supplements from that practice."""
        with self._lock:
            if self._supplements is None:
                self._supplements = [supplement_class() for supplement_class in PRACTICE_CATALOGUE.supplement_classes]
            return self._supplements

    def practice_named(self, word: str) -> PracticeGuidance:
        """The practice or practice supplement word names by its slug, name or short name; one CDD does not have raises
        CddGuidanceUnknown."""
        slug = _slug_of(word)
        every = [*self.practices(), *self.supplements()]
        found = next((practice for practice in every if slug in (practice.slug, practice.short_name.lower())), None)
        if found is None:
            raise CddGuidanceUnknown("practice", word, "CDD", [practice.slug for practice in every])
        return found

    def fidelity_named(self, named: list[str], word: str) -> FidelityGuidance:
        """The fidelity word names: by its slug, else by its own name among the practices named; one they do not have
        raises CddGuidanceUnknown naming the fidelities they have."""
        slug = _slug_of(word)
        by_slug = self.practices().answering(slug)
        if isinstance(by_slug, FidelityGuidance):
            return by_slug
        among = [practice for practice in self.practices() if practice.slug in named]
        found = next((fidelity for practice in among if (fidelity := practice.fidelities.called(slug)) is not None), None)
        if found is not None:
            return found
        if not among:
            raise CddGuidanceUnknown("fidelity", word, "CDD", [slug for practice in self.practices() for slug in practice.fidelity_slugs])
        place = " and ".join(_name_in_words(practice.slug) for practice in among)
        raise CddGuidanceUnknown("fidelity", word, place, [_slug_of(fidelity.name) for practice in among for fidelity in practice.fidelities.entries.values()])

    def format_named(self, fidelities: list[FidelityGuidance], word: str) -> str:
        """The format word names, as the fidelities write it (their outputs); with no fidelity named, or only ones that
        declare no output, any format a fidelity of CDD writes. One they do not write raises CddGuidanceUnknown."""
        name = "_".join(word.strip().lower().replace("-", " ").split())
        writing = [fidelity for fidelity in fidelities if fidelity.outputs]
        known = _once([output for fidelity in (writing or self._every_fidelity()) for output in fidelity.outputs])
        if name not in known:
            raise CddGuidanceUnknown("format", word, " and ".join(fidelity.slug for fidelity in writing) or "CDD", known)
        return name

    def _every_fidelity(self) -> list[FidelityGuidance]:
        return [fidelity for practice in self.practices() for fidelity in practice.fidelities.entries.values() if isinstance(fidelity, FidelityGuidance)]

    def action_named(self, word: str) -> str:
        """The action word names, as the action catalogue names it; one CDD does not have raises CddGuidanceUnknown."""
        name = "_".join(word.strip().lower().replace("-", " ").split())
        if name not in ACTION_CATALOGUE.names:
            raise CddGuidanceUnknown("action", word, "CDD", sorted(ACTION_CATALOGUE.names))
        return name

    def fidelity_mark(self, slug: str) -> dict:
        """The band's mark for the fidelity whose slug slug is; none for a slug no registered practice has."""
        fidelity = self.practices().answering(slug)
        practice = self.practices().practice_answering(slug)
        if not isinstance(fidelity, FidelityGuidance) or practice is None:
            return {}
        return {"practice_slug": practice.slug, "fidelity": slug, "stage": fidelity.stage, "practice": practice.short_name, "colour": practice.colour}

    def practice_mark(self, slug: str) -> dict:
        """The band's mark for a practice or practice supplement named with no fidelity of it; none for a slug no
        registered practice or supplement has."""
        practice = self.practices().answering(slug) or next((supplement for supplement in self.supplements() if supplement.slug == slug), None)
        if not isinstance(practice, PracticeGuidance):
            return {}
        return {"practice_slug": slug, "fidelity": "", "stage": "", "practice": practice.short_name, "colour": practice.colour}

    def stage_of(self, fidelity_slug: str) -> str:
        """The stage of the fidelity whose slug fidelity_slug is; empty for one no registered practice has."""
        fidelity = self.practices().answering(fidelity_slug)
        return fidelity.stage if isinstance(fidelity, FidelityGuidance) else ""


_HELD_PRACTICES = _HeldPractices()

# A word of a practice's slug this short is its initials, such as `ddd` or `ux`, read in capitals.
_INITIALS_LONGEST = 3


def _name_in_words(practice_slug: str) -> str:
    """A practice's name in words from its slug, such as Clean Engineering for `clean-engineering` and DDD for `ddd`."""
    return " ".join(word.upper() if len(word) <= _INITIALS_LONGEST else word.capitalize() for word in practice_slug.split("-"))


def _slug_of(word: str) -> str:
    """A name as a slug: `Clean Engineering` and `clean_engineering` both as `clean-engineering`."""
    return "-".join(word.strip().lower().replace("_", " ").split())


def _stage_of(fidelity_slug: str) -> str:
    """The stage of the fidelity fidelity_slug; empty while practices are not registered in this process."""
    try:
        return _HELD_PRACTICES.stage_of(fidelity_slug)
    except PracticesNotRegistered:
        return ""


def _once(words: list[str]) -> list[str]:
    """words in order, each once, none empty."""
    return list(dict.fromkeys(word for word in words if word))


class CddDirection:
    """*CddDirection* is the CDD guidance one step of a queue card uses: the practices it works in, their fidelities it
    works at, the formats it writes and the actions it runs, each named as CDD names it (practice and fidelity slugs,
    action names). The queue keeps it on the step, so the band draws the step's marks from it and never reads them out
    of the step's words."""

    def __init__(self, record: DirectionRecord) -> None:
        self._record: DirectionRecord = {part: list(record.get(part, [])) for part in DIRECTION_PARTS}  # type: ignore[misc]

    @classmethod
    def from_record(cls, given: Mapping) -> CddDirection:
        """The direction given names, each word checked against the registered practices and actions and written as
        CDD names it; a practice, fidelity or action CDD does not have raises *CddGuidanceUnknown*. A fidelity named by
        its slug brings its practice along; a format is one the fidelities named write."""
        named = _once([_HELD_PRACTICES.practice_named(word).slug for word in given.get("practices", [])])
        fidelities = [_HELD_PRACTICES.fidelity_named(named, word) for word in given.get("fidelities", [])]
        fidelity_practices = [fidelity.practice_guidance.slug for fidelity in fidelities if fidelity.practice_guidance is not None]
        return cls({
            "practices": _once([*named, *fidelity_practices]),
            "fidelities": _once([fidelity.slug for fidelity in fidelities]),
            "formats": _once([_HELD_PRACTICES.format_named(fidelities, word) for word in given.get("formats", [])]),
            "actions": _once([_HELD_PRACTICES.action_named(word) for word in given.get("actions", [])]),
        })

    @property
    def record(self) -> DirectionRecord:
        """What the queue's file keeps of it: each part that names something, as CDD names it."""
        return {part: list(words) for part, words in self._record.items() if words}  # type: ignore[return-value]

    @property
    def is_empty(self) -> bool:
        """Whether it names nothing, as a step given no direction."""
        return not any(self._record.values())

    def joined_with(self, other: CddDirection) -> CddDirection:
        """This direction and other together, each part's words once, this one's first: a card's direction is its
        steps' joined."""
        return CddDirection({part: _once([*self._record[part], *other._record[part]]) for part in DIRECTION_PARTS})  # type: ignore[misc]

    @property
    def marks(self) -> list[dict]:
        """What the band draws for each practice: the fidelity of it named, the stage that fidelity is in, and the
        practice's short name and colour; a practice named with no fidelity is drawn without one. A slug no registered
        practice has any more, or practices not registered in this process, draw nothing."""
        try:
            marks = [_HELD_PRACTICES.fidelity_mark(slug) for slug in self._record["fidelities"]]
            drawn = {mark["practice_slug"] for mark in marks if mark}
            marks += [_HELD_PRACTICES.practice_mark(slug) for slug in self._record["practices"] if slug not in drawn]
        except PracticesNotRegistered:
            return []
        return [{key: value for key, value in mark.items() if key != "practice_slug"} for mark in marks if mark]

    @property
    def words(self) -> str:
        """The direction in words, as the band's tip over its marks reads it: each practice's name with the stage and
        slug of its fidelity, then the actions and the formats, such as Stories · specification · stories-scenarios ·
        generate · markdown."""
        guidance = [" · ".join(part for part in (_name_in_words(self._practice_of(slug)), _stage_of(slug), slug) if part) for slug in self._record["fidelities"]]
        with_fidelity = {self._practice_of(slug) for slug in self._record["fidelities"]}
        guidance += [_name_in_words(slug) for slug in self._record["practices"] if slug not in with_fidelity]
        return " · ".join(part for part in ("; ".join(guidance), ", ".join(self._record["actions"]), ", ".join(self._record["formats"])) if part)

    def _practice_of(self, fidelity_slug: str) -> str:
        """The slug of the practice named whose fidelity fidelity_slug is: the longest practice slug it begins with."""
        return max((slug for slug in self._record["practices"] if fidelity_slug.startswith(f"{slug}-")), key=len, default="")

    @property
    def shown(self) -> dict:
        """What the band reads of it beside its step's text and state: its record, its marks and its words."""
        return {**self.record, "marks": self.marks, "words": self.words}
