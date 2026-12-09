from mamba import describe, it
from expects import be_none, expect, equal

import cdd_guidance.actions  # noqa: F401 — registers the actions a step's tool names
import cdd_guidance.practices  # noqa: F401 — registers the practices whose fidelities a step's tool names
from tools.prompt_queue.prompt_queue import Item
from tools.prompt_queue.step_tool import StepTool, _name_in_words


with describe(StepTool):

    with it("reads the action, fidelity and format a step names, with the fidelity's stage and its practice's short name and colour"):
        tool = StepTool.named_in("Scenarios: generate stories-scenarios in markdown (validate runs with it)")
        expect(tool.data).to(equal({"action": "generate", "fidelity": "stories-scenarios", "format": "markdown", "stage": "specification", "practice": "Stories", "colour": "#6BCB77",
                 "words": "Stories · specification · stories-scenarios · generate · markdown"}))

    with it("reads a practice whose slug has several words"):
        tool = StepTool.named_in("Model: generate clean-engineering-model in markdown")
        expect((tool.practice, tool.stage)).to(equal(("CE", "specification")))

    with it("reads the tool in words: its practice's name, stage, fidelity, action and format"):
        tool = StepTool.named_in("Fix: generate clean-engineering-model in markdown")
        expect(tool.words).to(equal("Clean Engineering · specification · clean-engineering-model · generate · markdown"))

    with it("writes a practice's short words in capitals"):
        tool = StepTool.named_in("Map: generate ddd-bounded-context in drawio")
        expect(tool.words).to(equal("DDD · discovery · ddd-bounded-context · generate · drawio"))

    with it("writes a two-letter practice's name in capitals"):
        tool = StepTool.named_in("Screens: generate ux-ia in drawio")
        expect(tool.words).to(equal("UX · discovery · ux-ia · generate · drawio"))

    with it("writes a one-word practice's name with its first letter in capital"):
        tool = StepTool.named_in("Map: generate stories-story-map in markdown")
        expect(tool.words).to(equal("Stories · discovery · stories-story-map · generate · markdown"))

    with describe("a practice's name in words, from its slug"):

        with it("puts each long word in its first letter's capital"):
            expect(_name_in_words("clean-engineering")).to(equal("Clean Engineering"))

        with it("writes the short word of a many-word name in capitals, the long word beside it with a first capital"):
            expect(_name_in_words("agent-bdd")).to(equal("Agent BDD"))

    with it("names no tool for a step that names none"):
        expect(StepTool.named_in("Run the unit specs and push")).to(be_none)

    with it("names no tool for a fidelity no practice has"):
        expect(StepTool.named_in("Notes: generate stories-poems in markdown")).to(be_none)

    with it("names no tool for a word before the fidelity that is no action"):
        expect(StepTool.named_in("Look at stories-scenarios in markdown")).to(be_none)

    with describe("an item's steps as the band reads them"):

        with it("carries the tool on a step naming one and leaves a step naming none as its text and state"):
            item = Item({"id": "a", "text": "Write the scenarios", "steps": [
                {"text": "Scenarios: generate stories-scenarios in markdown", "state": "pending"},
                {"text": "Run the unit specs and push", "state": "pending"},
            ]})
            expect(item.listed_steps).to(equal([
                {"text": "Scenarios: generate stories-scenarios in markdown", "state": "pending",
                 "tool": {"action": "generate", "fidelity": "stories-scenarios", "format": "markdown", "stage": "specification", "practice": "Stories", "colour": "#6BCB77",
                 "words": "Stories · specification · stories-scenarios · generate · markdown"}},
                {"text": "Run the unit specs and push", "state": "pending"},
            ]))

        with it("keeps only each step's text and state in the queue's file"):
            item = Item({"id": "a", "text": "Write the scenarios", "steps": [{"text": "Scenarios: generate stories-scenarios in markdown", "state": "pending"}]})
            expect(item.record["steps"]).to(equal([{"text": "Scenarios: generate stories-scenarios in markdown", "state": "pending"}]))
