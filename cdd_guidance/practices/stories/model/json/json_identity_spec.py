"""A story map written to story-graph.json carries each part's identity as its record's id, so the map read back from
JSON is known to hold the same nodes as the markdown or drawing it was rendered from."""

import json

from expects import equal, expect, have_key, contain
from mamba import before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.identified_story_map import identified_story_map, identities
from cdd_guidance.practices.stories.model.fixtures.round_trip_story_map import round_trip_story_map
from cdd_guidance.practices.stories.model.json.nodes import JsonStoryMap


with description("a story map saved as story-graph.json") as self:
    with context("whose parts carry identities"):
        with before.all:
            self.story_map = identified_story_map()
            self.text = JsonStoryMap().render(self.story_map)
            self.payload = json.loads(self.text)

        with it("should write an epic's identity as its record's id"):
            expect(self.payload["epics"][0]["id"]).to(equal(self.story_map.epics[0].identity))

        with it("should write an example's identity apart from its cells"):
            scenario = self.payload["epics"][0]["subEpics"][0]["stories"][0]["scenarios"][0]
            expect(scenario["examples"][0]).to(equal({"exampleName": "due bill", "exampleId": scenario["examples"][0]["exampleId"], "amount": "40"}))

        with it("should write an increment's identity as its record's id"):
            expect(self.payload["increments"][0]).to(have_key("id"))

        with it("should read back every part with the identity it was written with"):
            expect(identities(JsonStoryMap().parse(self.text))).to(equal(identities(self.story_map)))

    with context("whose parts carry none"):
        with it("should write no id"):
            expect(JsonStoryMap().render(round_trip_story_map())).not_to(contain('"id"'))
