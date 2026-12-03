"""JSON format story nodes - all seven StoryNode subtypes plus I/O.

Schema of ``story-graph.json`` (camelCase). Every epic, top-level or nested, has the same shape; nested epics sit
under ``subEpics``:

    {
      "examples": [{"exampleName": "...", "<cell>": "...", ...}],
      "epics": [
        {
          "name": "...",
          "sequentialOrder": 1,
          "estimate": "...",
          "examples": [...],
          "stories": [
            {
              "name": "...", "sequentialOrder": 1, "storyType": "user", "actors": ["..."],
              "backgrounds": [{"name": "background", "steps": [...], "examples": [...]}],
              "scenarios": [
                {"name": "...", "sequentialOrder": 1, "isOutline": false, "steps": [...], "examples": [...]}
              ]
            }
          ],
          "subEpics": [...],
          "links": {...}
        }
      ],
      "increments": [
        {"name": "...", "sequentialOrder": 1, "outcome": "...", "stories": ["Story name", ...],
         "decisionPrompt": "...", "slicingNotes": "..."}
      ]
    }

A step is ``{"keyword": "Given", "text": "...", "stepType": "given", "ands": [...]}``. An epic or a story drawn from the
knowledge graph keeps the links its node gave it under ``links`` (*NodeLinks*): ``{"entry": {"path": "...", "anchor":
"...", "line": 3}, "file": {...}, "screens": [{"name": "...", "path": "..."}]}``.

Every epic, story, background, scenario, step and increment that carries an identity writes it as its record's ``id``,
and every example as ``exampleId`` beside ``exampleName``, so a cell called ``id`` stays a cell. The map read back from
JSON is then known to hold the same nodes as the markdown or drawing it was rendered from.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from harness.guidance.practice_formats import OnFile, Written, named_from

from cdd_guidance.practices.stories.model.node_links import NodeLinks
from cdd_guidance.practices.stories.model.story_map_files import source_at


from cdd_guidance.practices.stories.model.story_map import (
    Background,
    Epic,
    Examples,
    Increment,
    Scenario,
    Step,
    StepType,
    Story,
    StoryMap,
    StoryNode,
    StoryType,
)

# What story-graph.json holds once it is read as JSON: an object of the schema above, until it is checked.
type JsonDocument = object


# -- Records of the plain parts every story node holds -------------------------

def _example_records(examples: Examples) -> List[Dict[str, str]]:
    """Each example as its name under ``exampleName`` beside its own cells, so a cell named ``example`` stays a
    cell."""
    records = []
    for name, example in examples.items():
        cells = {key: "" if value is None else str(value) for key, value in example.cells().items()}
        identity = {"exampleId": example.identity} if example.identity else {}
        records.append({"exampleName": name, **identity, **cells})
    return records


def _identified(payload: Dict[str, Any], node: StoryNode) -> Dict[str, Any]:
    """payload with node's identity as its ``id``, first; as it is for a node no format gave one."""
    return {"id": node.identity, **payload} if node.identity else payload


def _take_identity(node: StoryNode, record: Dict[str, Any]) -> None:
    """Give node the identity record names as its ``id``; none for a record that names none."""
    node.identity = str(record.get("id", "") or "")


def _with_links(payload: Dict[str, Any], links: NodeLinks) -> Dict[str, Any]:
    """payload with the links its part carries under ``links``; as it is for a part that carries none."""
    record = links.record()
    return {**payload, "links": record} if record else payload


def _take_examples(examples: Examples, record: Dict[str, Any]) -> None:
    for index, record_cells in enumerate(record.get("examples") or [], start=1):
        label = str(record_cells.get("exampleName") or record_cells.get("example") or record_cells.get("name") or f"example-{index}")
        cells = {key: value for key, value in record_cells.items() if key not in ("exampleName", "exampleId")}
        examples[label] = cells if set(cells) - {"example"} else label
        examples[label].identity = str(record_cells.get("exampleId", "") or "")


# -- Leaf node types: each reads and writes its own record ----------------------

class JsonStep(Step):
    """A step as ``{"keyword": "Given", "text": "...", "stepType": "given", "ands": [...]}``."""

    def as_record(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"keyword": self.keyword, "text": self.text}
        if self.phase:
            payload["stepType"] = self.phase
        if self.ands:
            payload["ands"] = [extra.as_record() for extra in self.ands]
        for key, value in (("concepts", self.concepts), ("values", self.values)):
            if value:
                payload[key] = list(value)
        if self.actor:
            payload["actor"] = self.actor
        return _identified(payload, self)

    @classmethod
    def from_record(cls, record: Dict[str, Any], order: int) -> "JsonStep":
        phase = record.get("stepType")
        step = cls(str(record.get("text", "")), StepType(phase) if phase else None, order)
        step.keyword = str(record.get("keyword", ""))
        step.concepts = list(record.get("concepts") or [])
        step.values = list(record.get("values") or [])
        step.actor = str(record.get("actor", "") or "")
        step.ands = [cls.from_record(extra, index) for index, extra in enumerate(record.get("ands") or [], start=1)]
        _take_identity(step, record)
        return step

    @classmethod
    def all_from(cls, record: Dict[str, Any]) -> List["JsonStep"]:
        """The steps a scenario's or background's record lists, in order."""
        return [cls.from_record(step, order) for order, step in enumerate(record.get("steps") or [], start=1)]


class JsonBackground(Background):
    """A background as ``{"name": "background", "steps": [...], "examples": [...]}``."""

    step_class = JsonStep

    def as_record(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"name": self.name, "steps": [step.as_record() for step in self.steps]}
        records = _example_records(self.examples)
        if records:
            payload["examples"] = records
        return _identified(payload, self)

    @classmethod
    def from_record(cls, record: Dict[str, Any], order: int) -> "JsonBackground":
        background = cls(record.get("name") or "background", order)
        background.steps = JsonStep.all_from(record)
        _take_examples(background.examples, record)
        _take_identity(background, record)
        return background


class JsonIncrement(Increment):
    def as_record(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "name": self.name,
            "sequentialOrder": self.sequential_order,
            "stories": [story.name for story in self.stories],
        }
        if self.outcome:
            payload["outcome"] = self.outcome
        if self.decision_prompt:
            payload["decisionPrompt"] = self.decision_prompt
        if self.slicing_notes:
            payload["slicingNotes"] = self.slicing_notes
        return _identified(payload, self)

    @classmethod
    def from_record(cls, record: Dict[str, Any], story_map: "StoryMap") -> "JsonIncrement":
        """The increment a record lists, delivering story_map's own story for each name it gives."""
        named = [item.get("name") if isinstance(item, dict) else str(item) for item in record.get("stories", [])]
        increment = cls(
            name=record["name"],
            sequential_order=int(record.get("sequentialOrder", 0)),
            stories=story_map.descendants.stories_named(named),
        )
        increment.outcome = str(record.get("outcome", "") or "")
        increment.decision_prompt = str(record.get("decisionPrompt", "") or "")
        increment.slicing_notes = str(record.get("slicingNotes", "") or "")
        _take_identity(increment, record)
        return increment


class JsonScenario(Scenario):
    step_class = JsonStep
    background_class = JsonBackground

    def as_record(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "name": self.name,
            "sequentialOrder": self.sequential_order,
            "steps": [step.as_record() for step in self.steps],
        }
        if self.is_outline:
            payload["isOutline"] = True
        records = _example_records(self.examples)
        if records:
            payload["examples"] = records
        if self.backgrounds:
            payload["backgrounds"] = [background.as_record() for background in self.backgrounds]
        return _identified(payload, self)

    @classmethod
    def from_record(cls, record: Dict[str, Any]) -> "JsonScenario":
        scenario = cls(record.get("name", "Scenario"), int(record.get("sequentialOrder", 0)))
        scenario.is_outline = bool(record.get("isOutline", False))
        scenario.steps = JsonStep.all_from(record)
        _take_examples(scenario.examples, record)
        for background in record.get("backgrounds") or []:
            scenario.backgrounds.append(JsonBackground.from_record(background, len(scenario.backgrounds) + 1))
        _take_identity(scenario, record)
        return scenario


class JsonStory(Story):
    scenario_class = JsonScenario
    background_class = JsonBackground

    def as_record(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "name": self.name,
            "sequentialOrder": self.sequential_order,
            "storyType": self.story_type.value,
            "scenarios": [scenario.as_record() for scenario in self.scenarios],
        }
        if self.backgrounds:
            payload["backgrounds"] = [background.as_record() for background in self.backgrounds]
        if self.actors:
            payload["actors"] = list(self.actors)
        if self.domain_terms:
            payload["domainTerms"] = list(self.domain_terms)
        if self.evidence:
            payload["evidence"] = list(self.evidence)
        return _with_links(_identified(payload, self), self.node_links)

    @classmethod
    def from_record(cls, record: Dict[str, Any]) -> "JsonStory":
        story = cls(
            record["name"],
            int(record.get("sequentialOrder", 0)),
            StoryType(record.get("storyType", "user")),
        )
        actors = record.get("actors")
        if actors is None and record.get("actor"):
            actors = [record["actor"]]
        if actors:
            story.actors = list(actors) if isinstance(actors, list) else [str(actors)]
        if record.get("domainTerms"):
            story.domain_terms = list(record["domainTerms"])
        if record.get("evidence"):
            story.evidence = list(record["evidence"])
        story.node_links = NodeLinks.from_record(record.get("links"))
        for background in record.get("backgrounds") or []:
            story.backgrounds.append(JsonBackground.from_record(background, len(story.backgrounds) + 1))
        for scenario in record.get("scenarios", []):
            story.scenarios.append(JsonScenario.from_record(scenario))
        _take_identity(story, record)
        return story


class JsonEpic(Epic):
    story_class = JsonStory

    def as_record(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "name": self.name,
            "sequentialOrder": self.sequential_order,
            "subEpics": [child.as_record() for child in self.epics],
            "stories": [story.as_record() for story in self.stories],
        }
        if self.estimate:
            payload["estimate"] = self.estimate
        records = _example_records(self.examples)
        if records:
            payload["examples"] = records
        return _with_links(_identified(payload, self), self.node_links)

    @classmethod
    def from_record(cls, record: Dict[str, Any]) -> "JsonEpic":
        epic = cls(record["name"], int(record.get("sequentialOrder", 0)))
        epic.estimate = str(record.get("estimate", "") or "")
        epic.node_links = NodeLinks.from_record(record.get("links"))
        for child in record.get("subEpics", []):
            epic.epics.append(cls.from_record(child))
        for story in record.get("stories", []):
            epic.stories.append(JsonStory.from_record(story))
        _take_examples(epic.examples, record)
        _take_identity(epic, record)
        return epic


# -- Root node + I/O -----------------------------------------------------------

class JsonParseError(Exception):
    """Raised when a document does not conform to the story-graph.json schema."""


class JsonStoryMap(StoryMap):
    """The story map as story-graph.json. render copies a story map into this format and writes it; parse reads the
    text into this map."""

    epic_class = JsonEpic
    increment_class = JsonIncrement

    def render(self, canonical: StoryMap, written: Written = Written()) -> str:
        """canonical as story-graph.json text: copied into a JSON map, which writes itself."""
        return (canonical if isinstance(canonical, JsonStoryMap) else self.copy_of(canonical)).save()

    def save(self) -> str:
        payload: Dict[str, Any] = {"epics": [epic.as_record() for epic in self.epics]}
        records = _example_records(self.examples)
        if records:
            payload["examples"] = records
        if self.increments:
            payload["increments"] = [increment.as_record() for increment in self.increments]
        return json.dumps(payload, indent=2)

    def parse(self, text: str, file: str = "") -> "JsonStoryMap":
        """Read story-graph.json text into this map, and return it."""
        try:
            payload = json.loads(text)
        except json.JSONDecodeError as err:
            raise JsonParseError(f"Not valid JSON: {err}") from err
        self._guard_schema(payload)
        self.epics.refill(JsonEpic.from_record(record) for record in payload.get("epics", []))
        _take_examples(self.examples, payload)
        self.increments.refill([JsonIncrement.from_record(record, self) for record in payload.get("increments", [])])
        return self

    def read_file(self, path: Path, project: Path, on_file: OnFile = None) -> "JsonStoryMap":
        """The story map the story-graph.json at path holds, read into this map, every epic and story naming the file
        as a path from project; text that does not read is a JsonParseError naming the file, not a missing story
        map."""
        try:
            return super().read_file(path, project, on_file)
        except JsonParseError as err:
            raise JsonParseError(f"{named_from(project, path)}: {err}") from err

    def placed_in(self, file: str, text: str) -> "JsonStoryMap":
        """This map, read from the story-graph.json called file, naming that file as its own too."""
        super().placed_in(file, text)
        self.source = source_at(file, 1)
        return self


    def _guard_schema(self, document: JsonDocument) -> None:
        if not isinstance(document, dict):
            raise JsonParseError("Root must be an object")
        if "epics" not in document:
            raise JsonParseError("Missing required 'epics' key")
        if not isinstance(document["epics"], list):
            raise JsonParseError("'epics' must be a list")
