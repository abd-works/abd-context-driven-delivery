"""A story map written to story-graph.json carries each part's identity, under the model's own name, so the map read back
from JSON is known to hold the same nodes as the markdown or drawing it was rendered from, and an increment names the
stories it delivers by their identities."""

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

        with it("should write an epic's identity as the model names it"):
            expect(self.payload["epics"][0]["identity"]).to(equal(self.story_map.epics[0].identity))

        with it("should write an example as its identity, its name and its row"):
            scenario = self.payload["epics"][0]["epics"][0]["stories"][0]["scenarios"][0]
            example = scenario["examples"][0]
            expect({key: example[key] for key in ("name", "row")}).to(equal({"name": "due bill", "row": {"amount": "40"}}))

        with it("should write an increment's identity as the model names it"):
            expect(self.payload["increments"][0]).to(have_key("identity"))

        with it("should name each story an increment delivers by its identity"):
            delivered = self.story_map.increments[0].stories
            expect(self.payload["increments"][0]["stories"]).to(equal([{"identity": story.identity} for story in delivered]))

        with it("should read back the stories an increment retires as the map's own stories"):
            story_map = identified_story_map()
            story_map.increments[0].retires = [story_map.descendants.stories()[-1]]
            read = JsonStoryMap().parse(JsonStoryMap().render(story_map))
            expect([story.identity for story in read.increments[0].retires]).to(equal([story_map.descendants.stories()[-1].identity]))

        with it("should read back every part with the identity it was written with"):
            expect(identities(JsonStoryMap().parse(self.text))).to(equal(identities(self.story_map)))

    with context("whose parts carry none"):
        with it("should write each part with an empty identity"):
            expect(json.loads(JsonStoryMap().render(round_trip_story_map()))["epics"][0]["identity"]).to(equal(""))
