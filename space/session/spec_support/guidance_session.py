"""A session working on one practice alone at the stages chosen, for the specs of its stages, rules, violations and files
filter: its record, live graph and overlays are the boundary, so the record holds only what they read, the live graph
holds the violations given, and the overlays are made by name."""

from types import SimpleNamespace

from harness.guidance.practice import Practice
from harness.guidance.session_stages import Stages
from space.session.practices.files_filter import FilesFilter
from space.session.practices.rules_chosen import SessionRulesChosen
from space.session.practices.violations import Violations

# The answer the session is read in: what it counts is held for it.
ANSWER = 1


class GuidanceRecord:
    """A session's record holding the guidance part of session.json: the version, the stages chosen, the files shown, and
    which rules are counted and on."""

    def __init__(self, stages: list[str] | None = None, rules_on: list[str] | None = None) -> None:
        self.fields = SimpleNamespace(guidance=SimpleNamespace(version=0, stages=stages, files_shown="session", rules_counted=True, rules_on=list(rules_on or []), rules_off=[], cross_file=False, chips={}))

    @property
    def fields_on_disk(self):
        return self.fields

    def update(self, change, said: str) -> None:
        change(self.fields)

    def read_again(self) -> None:
        pass


class LiveGraph:
    """A session's live graph holding one violation of rule on the nodes of practice. Each violation it hands over is new
    and has no hash, as a *HeldViolation* need not; it counts how often it is asked."""

    def __init__(self, practice: str, rule: str) -> None:
        self._practice = practice
        self._rule = rule
        self.asks = 0
        self.checkout_graph = None

    def violations_held(self, practice: str) -> list[SimpleNamespace]:
        self.asks += 1
        return [SimpleNamespace(rule=self._rule, node_id="Ticket.settings_of", practice=practice)] if practice == self._practice else []


class PatternsMade:
    """The pattern overlays a session made for the overlays it names, counting how often one is made."""

    made = 0

    @classmethod
    def of(cls, overlays: tuple[str, ...]):
        from harness.graph.pattern_overlays import PatternOverlays

        cls.made += 1
        return PatternOverlays(list(overlays))


class _ChoosingSession(SimpleNamespace):
    """The session's parts as plain attributes, with its pattern overlays made by name each time they are asked for, as
    the session makes them."""

    @property
    def pattern_overlays(self):
        return PatternsMade.of(tuple(self.overlays))


class EnabledPractice(Practice):
    """A session's practice that is on, whatever its session's record keeps."""

    @property
    def enabled(self) -> bool:
        return True


def session_choosing(practice, stages: list[str], live_graph: LiveGraph, overlays: tuple[str, ...] = (), rules_on: list[str] | None = None) -> SimpleNamespace:
    """A session working on practice alone in stages, its live graph live_graph, overlaying the patterns named in
    overlays, with the collections of rules called rules_on turned on."""
    session = _ChoosingSession(record=GuidanceRecord(stages, rules_on), answer=ANSWER, session_graph=live_graph, overlays=list(overlays))
    session.practices = SimpleNamespace(every=[EnabledPractice(practice, session)])
    session.stages = Stages(session)
    session.rules = SessionRulesChosen(session)
    session.files_filter = FilesFilter(session)
    session.violations_of = lambda owner: Violations(session, owner)
    session.guidance_version = SimpleNamespace(changed=lambda: None)
    # The practice's rules ask the session it works in whether they are on.
    practice.session = session
    return session
