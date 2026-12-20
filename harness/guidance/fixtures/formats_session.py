"""A session's formats over stand-in fidelities, for the specs of the master format and of how far each format has
written: the session's files, graph and change log are the boundary, so each fidelity is the formats it offers and
keeps, and the graph and log are given."""

from types import SimpleNamespace

from harness.markdown import format as markdown_format
from harness.guidance.formats import Formats
from space.session.practices.guidance_selection import GuidanceSelection
from harness.guidance.practice import Fidelity

# The formats a session's fidelities offer, in the order a page shows them: diagrams, prose, code.
OFFERED = ["diagram", "markdown", "code"]
# Each stage's fidelity as its practice document names its default master.
DEFAULT_MASTERS = {"discovery": "diagram", "specification": "markdown", "implementation": "code"}


class Fields:
    """The guidance part of session.json, and what each practice keeps for its fidelities."""

    def __init__(self, chips: dict[str, bool]) -> None:
        self.guidance = SimpleNamespace(version=0, chips=dict(chips), master_format="")
        self._fidelities: dict[tuple[str, str], SimpleNamespace] = {}

    def practice(self, practice: str):
        return SimpleNamespace(fidelity=lambda name: self._fidelities.setdefault((practice, name), SimpleNamespace(formats=None, drawn_from="")))


class Record:
    """A session's record holding the fields the session's formats read and write, as session.json holds them."""

    def __init__(self, chips: dict[str, bool]) -> None:
        self.fields = Fields(chips)

    @property
    def fields_on_disk(self):
        return self.fields

    def update(self, change, said: str) -> None:
        change(self.fields)

    def read_again(self) -> None:
        pass


class StandInPractice:
    """A practice of the session: its name, and its part of session.json."""

    def __init__(self, name: str, session) -> None:
        self.name = name
        self.session = session

    @property
    def fields(self):
        return self.session.record.fields.practice(self.name)

    def change(self, change, said: str) -> None:
        self.session.record.update(lambda fields: change(fields.practice(self.name)), said)


class StandInFidelity(Fidelity):
    """One fidelity writing a drawing, prose and code, as the session keeps it: the formats it offers, those chosen until
    a press changes them, and whether format alignment compares its formats, which it does unless told. Its files are
    the boundary, so it has none."""

    def __init__(self, practice: StandInPractice, stage: str, offered: tuple[str, ...], chosen: tuple[str, ...], default_master: str) -> None:
        guidance = SimpleNamespace(name=f"{stage}_work", slug=f"{practice.name}-{stage}-work", stage=stage, practice_guidance=SimpleNamespace(key=practice.name), default_master=default_master, own_format=markdown_format.Format("markdown"))
        super().__init__(practice, guidance)
        self._offered_names = list(offered)
        self._chosen_names = [name for name in offered if markdown_format.Format(name).group in chosen]
        self.compared = True

    @property
    def offered_formats(self) -> list[str]:
        return list(self._offered_names)

    @property
    def switched_on(self) -> list[str]:
        return list(self._chosen_names)

    @property
    def is_compared(self) -> bool:
        return self.compared

    def follow_in_log(self, chosen: list[str], left_out: list[str]) -> None:
        pass


class FormatsSession:
    """A session covering the fidelities given, each by its stage, with the chips chosen on."""

    def __init__(self, chosen: tuple[str, ...], stages: tuple[str, ...] = ("discovery",), practice: str = "stories", offered: dict[str, tuple[str, ...]] | None = None, session_graph=None) -> None:
        self.record = Record({name: name in chosen for name in OFFERED})
        self.formats = Formats(self)
        self.log = SimpleNamespace(by=lambda _: SimpleNamespace(failure=lambda failure, tool: None))
        owner = StandInPractice(practice, self)
        masters = {**DEFAULT_MASTERS, **({"specification": "diagram"} if practice == "ux" else {})}
        self.fidelities = [StandInFidelity(owner, stage, (offered or {}).get(stage, ("drawio", "markdown", "python")), chosen, masters[stage]) for stage in stages]
        self.session_graph = session_graph
        self.guidance = CoveringSelection(self, [SimpleNamespace(session_output=fidelity) for fidelity in self.fidelities])

    def validation_reports_of(self, fidelity: object) -> None:
        """A stand-in fidelity keeps no validation reports."""
        return None

    def written_files_of(self, fidelity: object) -> None:
        """A stand-in fidelity writes no files."""
        return None

    def press(self, name: str) -> None:
        """A press of the format's chip that is On or Off: on turns it off, off turns it on."""
        self.formats.enable(name, name not in self.formats.enabled)

    def drawn_from(self, stage: str = "discovery") -> str:
        return self.record.fields.practice("stories").fidelity(f"{stage}_work").drawn_from

    def keep_drawn_from(self, group: str) -> None:
        self.record.fields.practice("stories").fidelity("discovery_work").drawn_from = group




class CoveringSelection(GuidanceSelection):
    """The session's guidance selection, covering the fidelities given."""

    def __init__(self, session: FormatsSession, covered: list) -> None:
        super().__init__(session)
        self._covered_given = covered

    @property
    def covered(self):
        return list(self._covered_given)
