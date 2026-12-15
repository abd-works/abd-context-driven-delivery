from mamba import before, context, describe, it
from expects import contain, equal, expect, raise_error

import cdd_guidance.actions  # noqa: F401 — registers the actions a direction names
import cdd_guidance.practices  # noqa: F401 — registers the practices whose fidelities a direction names
from tools.prompt_queue.cdd_direction import CddDirection, CddGuidanceUnknown

STORIES_SCENARIOS = {"practices": ["Stories"], "fidelities": ["scenarios"], "formats": ["markdown"], "actions": ["generate"]}
CLEAN_ENGINEERING_CODE = {"practices": ["Clean Engineering"], "fidelities": ["code"], "formats": ["python"], "actions": ["generate"]}


with describe(CddDirection):

    with context("that names a practice, its fidelity, a format and an action"):
        with before.each:
            self.direction = CddDirection.from_record(STORIES_SCENARIOS)

        with it("keeps each as CDD names it: the practice's slug and the fidelity's"):
            expect(self.direction.record).to(equal({"practices": ["stories"], "fidelities": ["stories-scenarios"], "formats": ["markdown"], "actions": ["generate"]}))

        with it("marks the fidelity with its stage and its practice's short name and colour"):
            expect(self.direction.marks).to(equal([{"fidelity": "stories-scenarios", "stage": "specification", "practice": "Stories", "colour": "#6BCB77"}]))

        with it("reads in words as the practice's name, stage, fidelity, action and format"):
            expect(self.direction.words).to(equal("Stories · specification · stories-scenarios · generate · markdown"))

        with it("shows the band its record with its marks and words"):
            expect(sorted(self.direction.shown)).to(equal(["actions", "fidelities", "formats", "marks", "practices", "words"]))

    with context("that names a practice by its short name and a fidelity of it by its slug"):
        with it("finds the practice and keeps the fidelity's slug once"):
            direction = CddDirection.from_record({"practices": ["CE"], "fidelities": ["clean-engineering-model"]})
            expect(direction.record).to(equal({"practices": ["clean-engineering"], "fidelities": ["clean-engineering-model"]}))

    with context("that names a fidelity by its slug and no practice"):
        with it("brings the fidelity's practice along"):
            expect(CddDirection.from_record({"fidelities": ["ddd-bounded-context"]}).record["practices"]).to(equal(["ddd"]))

    with context("that names a practice and no fidelity"):
        with it("marks the practice alone"):
            expect(CddDirection.from_record({"practices": ["UX"]}).marks).to(equal([{"fidelity": "", "stage": "", "practice": "UX", "colour": "#E84393"}]))

        with it("reads in words as the practice's name"):
            expect(CddDirection.from_record({"practices": ["clean_engineering"]}).words).to(equal("Clean Engineering"))

    # Card 5a3e470bceeb: a step about tests alone names TDD, the supplement every implementation fidelity works under,
    # as the robots' CDD tool list says, and the queue refused it as no practice of CDD.
    with context("that names a practice supplement, as a step about tests alone names TDD"):
        with before.each:
            self.direction = CddDirection.from_record({"practices": ["tdd"], "actions": ["validate"]})

        with it("keeps the supplement by its slug"):
            expect(self.direction.record).to(equal({"practices": ["tdd"], "actions": ["validate"]}))

        with it("marks the supplement alone, in its own colour"):
            expect(self.direction.marks).to(equal([{"fidelity": "", "stage": "", "practice": "TDD", "colour": "#FFD93D"}]))

        with it("reads in words as the supplement's name"):
            expect(self.direction.words).to(equal("TDD · validate"))

    with context("that names a practice supplement beside the practice whose fidelity it supplements"):
        with it("keeps both, with the practice's fidelity"):
            direction = CddDirection.from_record({"practices": ["Clean Engineering", "TDD"], "fidelities": ["code"]})
            expect(direction.record).to(equal({"practices": ["clean-engineering", "tdd"], "fidelities": ["clean-engineering-code"]}))

    with context("that names a fidelity the practice does not have"):
        with it("is refused, naming the word and the fidelities the practice has"):
            expect(lambda: CddDirection.from_record({"practices": ["Stories"], "fidelities": ["wireframes"]})).to(
                raise_error(CddGuidanceUnknown, "No fidelity 'wireframes' in Stories; Stories has: story-map, scenarios, acceptance-tests, hardening."))

    with context("that names a bare fidelity and no practice it belongs to"):
        with it("is refused, naming every fidelity slug of CDD"):
            expect(lambda: CddDirection.from_record({"fidelities": ["wireframes"]})).to(raise_error(CddGuidanceUnknown, contain("stories-scenarios")))

    with context("that names a practice CDD does not have"):
        with it("is refused, naming CDD's practices"):
            expect(lambda: CddDirection.from_record({"practices": ["Poems"]})).to(raise_error(CddGuidanceUnknown, contain("clean-engineering")))

        with it("is refused, naming CDD's practice supplements too"):
            expect(lambda: CddDirection.from_record({"practices": ["Poems"]})).to(raise_error(CddGuidanceUnknown, contain("bdd, tdd, performance.")))

    with context("that names an action CDD does not have"):
        with it("is refused, naming CDD's actions"):
            expect(lambda: CddDirection.from_record({"actions": ["publish"]})).to(raise_error(CddGuidanceUnknown, contain("generate")))

    with context("that names a format its fidelity does not write"):
        with it("is refused, naming the formats the fidelity writes"):
            expect(lambda: CddDirection.from_record({"fidelities": ["clean-engineering-code"], "formats": ["drawio"]})).to(
                raise_error(CddGuidanceUnknown, contain("No format 'drawio' in clean-engineering-code; clean-engineering-code has: python")))

    with context("joined with another"):
        with it("holds both directions' practices, fidelities, formats and actions, each once, in order"):
            joined = CddDirection.from_record(STORIES_SCENARIOS).joined_with(CddDirection.from_record(CLEAN_ENGINEERING_CODE))
            expect(joined.record).to(equal({"practices": ["stories", "clean-engineering"], "fidelities": ["stories-scenarios", "clean-engineering-code"],
                                            "formats": ["markdown", "python"], "actions": ["generate"]}))

    with context("that names nothing"):
        with it("is empty and keeps nothing"):
            direction = CddDirection.from_record({})
            expect((direction.is_empty, direction.record)).to(equal((True, {})))
