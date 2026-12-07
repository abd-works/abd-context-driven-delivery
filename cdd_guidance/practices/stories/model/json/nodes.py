"""JSON format story nodes - all seven StoryNode subtypes plus I/O.

``story-graph.json`` is a straight dump of the story model: every record carries the model's own field names, and each
node its ``type``, ``identity``, ``name``, ``sequential_order`` and ``description_text``. Every epic, top-level or
nested, has the same shape; nested epics sit under ``epics``, as ``Epic.epics`` holds them:

    {
      "description_text": "...",
      "examples": [{"identity": "...", "name": "...", "row": {"<column>": "..."}}],
      "epics": [
        {
          "type": "Epic", "identity": "...", "name": "...", "sequential_order": 1, "description_text": "...",
          "estimate": "...",
          "examples": [...],
          "stories": [
            {
              "type": "Story", "identity": "...", "name": "...", "sequential_order": 1, "description_text": "...",
              "story_type": "user", "actors": ["..."], "domain_terms": [...], "evidence": [...],
              "notes": "...", "front_matter": "...",
              "backgrounds": [{"type": "Background", "name": "background", "steps": [...], "examples": [...]}],
              "scenarios": [
                {"type": "Scenario", "name": "...", "sequential_order": 1, "is_outline": false, "steps": [...],
                 "examples": [...]}
              ]
            }
          ],
          "epics": [...],
          "links": {...}
        }
      ],
      "increments": [
        {"type": "Increment", "identity": "...", "name": "...", "sequential_order": 1, "outcome": "...",
         "stories": [{"identity": "..."}], "retires": [{"identity": "..."}], "decision_prompt": "...", "slicing_notes": "..."}
      ]
    }

A step is ``{"type": "Step", "identity": "...", "keyword": "Given", "text": "...", "step_type": "given", "ands": [...]}``.
An increment names each story it delivers, and each it retires, by the story's identity; a story that carries none yet is named by its name
(``{"name": "..."}``), the only name a map whose identities were never given has. An epic or a story drawn from the
knowledge graph keeps the links its node gave it under ``links`` (*NodeLinks*): ``{"entry": {"path": "...", "anchor":
"...", "line": 3}, "file": {...}, "screens": [{"name": "...", "path": "..."}]}``.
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

def _example_records(examples: Examples) -> List[Dict[str, Any]]:
    """Each example as the model holds it: its identity, its name, and its row of cells."""
    return [
        {"identity": example.identity, "name": name, "row": {key: "" if value is None else str(value) for key, value in example.cells().items()}}
        for name, example in examples.items()
    ]


def _identified(payload: Dict[str, Any], node: StoryNode) -> Dict[str, Any]:
    """payload after what every node of the map is written with: its type, its identity, and its description."""
    return {"type": node.semantic_type(), "identity": node.identity, **payload, "description_text": node.description_text}


def _take_identity(node: StoryNode, record: Dict[str, Any]) -> None:
    """Give node the identity and the description its record names."""
    node.identity = str(record.get("identity", "") or "")
    node.description_text = str(record.get("description_text", "") or "")


def _with_links(payload: Dict[str, Any], links: NodeLinks) -> Dict[str, Any]:
    """payload with the links its part carries under ``links``; as it is for a part that carries none."""
    record = links.record()
    return {**payload, "links": record} if record else payload


def _take_examples(examples: Examples, record: Dict[str, Any]) -> None:
    for index, example in enumerate(record.get("examples") or [], start=1):
        label = str(example.get("name") or f"example-{index}")
        cells = dict(example.get("row") or {})
        examples[label] = cells if set(cells) - {"example"} else label
        examples[label].identity = str(example.get("identity", "") or "")


# -- Leaf node types: each reads and writes its own record ----------------------

class JsonStep(Step):
    """A step as ``{"keyword": "Given", "text": "...", "step_type": "given", "ands": [...]}``."""

    def as_record(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"keyword": self.keyword, "text": self.text}
        if self.phase:
            payload["step_type"] = self.phase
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
        phase = record.get("step_type")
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
        payload["examples"] = _example_records(self.examples)
        return _identified(payload, self)

    @classmethod
    def from_record(cls, record: Dict[str, Any], order: int) -> "JsonBackground":
        background = cls(record.get("name") or "background", order)
        background.steps = JsonStep.all_from(record)
        _take_examples(background.examples, record)
        _take_identity(background, record)
        return background


def _named(story: "Story") -> Dict[str, Any]:
    """A story as an increment names it: by its identity, else by its name."""
    return {"identity": story.identity} if story.identity else {"name": story.name}


def _named_in(stories: List["Story"], items: List[Dict[str, Any]]) -> List["Story"]:
    """The stories of stories each item names, by identity or by name; an item naming none is left out."""
    found = [
        next((story for story in stories if (story.identity == item["identity"] if item.get("identity") else story.name == item.get("name"))), None)
        for item in items
    ]
    return [story for story in found if story is not None]


class JsonIncrement(Increment):
    def as_record(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "name": self.name,
            "sequential_order": self.sequential_order,
            "stories": [_named(story) for story in self.stories],
        }
        if self.retires:
            payload["retires"] = [_named(story) for story in self.retires]
        if self.outcome:
            payload["outcome"] = self.outcome
        if self.decision_prompt:
            payload["decision_prompt"] = self.decision_prompt
        if self.slicing_notes:
            payload["slicing_notes"] = self.slicing_notes
        return _identified(payload, self)

    @classmethod
    def from_record(cls, record: Dict[str, Any], story_map: "StoryMap") -> "JsonIncrement":
        """The increment a record lists, delivering story_map's own story for each identity it gives, or each name a
        story that carries no identity is given by."""
        stories = story_map.descendants.stories()
        increment = cls(
            name=record["name"],
            sequential_order=int(record.get("sequential_order", 0)),
            stories=_named_in(stories, record.get("stories", [])),
        )
        increment.retires = _named_in(stories, record.get("retires", []))
        increment.outcome = str(record.get("outcome", "") or "")
        increment.decision_prompt = str(record.get("decision_prompt", "") or "")
        increment.slicing_notes = str(record.get("slicing_notes", "") or "")
        _take_identity(increment, record)
        return increment


class JsonScenario(Scenario):
    step_class = JsonStep
    background_class = JsonBackground

    def as_record(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "name": self.name,
            "sequential_order": self.sequential_order,
            "steps": [step.as_record() for step in self.steps],
            "is_outline": self.is_outline,
        }
        payload["examples"] = _example_records(self.examples)
        payload["backgrounds"] = [background.as_record() for background in self.backgrounds]
        return _identified(payload, self)

    @classmethod
    def from_record(cls, record: Dict[str, Any]) -> "JsonScenario":
        scenario = cls(record.get("name", "Scenario"), int(record.get("sequential_order", 0)))
        scenario.is_outline = bool(record.get("is_outline", False))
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
            "sequential_order": self.sequential_order,
            "story_type": self.story_type.value,
            "scenarios": [scenario.as_record() for scenario in self.scenarios],
            "backgrounds": [background.as_record() for background in self.backgrounds],
            "actors": list(self.actors),
            "domain_terms": list(self.domain_terms),
            "evidence": list(self.evidence),
            "notes": self.notes,
            "front_matter": self.front_matter,
        }
        return _with_links(_identified(payload, self), self.node_links)

    @classmethod
    def from_record(cls, record: Dict[str, Any]) -> "JsonStory":
        story = cls(
            record["name"],
            int(record.get("sequential_order", 0)),
            StoryType(record.get("story_type", "user")),
        )
        story.actors = list(record.get("actors") or [])
        story.domain_terms = list(record.get("domain_terms") or [])
        story.evidence = list(record.get("evidence") or [])
        story.take_notes(str(record.get("notes", "") or ""))
        story.front_matter = str(record.get("front_matter", "") or "")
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
            "sequential_order": self.sequential_order,
            "epics": [child.as_record() for child in self.epics],
            "stories": [story.as_record() for story in self.stories],
        }
        if self.estimate:
            payload["estimate"] = self.estimate
        payload["examples"] = _example_records(self.examples)
        return _with_links(_identified(payload, self), self.node_links)

    @classmethod
    def from_record(cls, record: Dict[str, Any]) -> "JsonEpic":
        epic = cls(record["name"], int(record.get("sequential_order", 0)))
        epic.estimate = str(record.get("estimate", "") or "")
        epic.node_links = NodeLinks.from_record(record.get("links"))
        for child in record.get("epics", []):
            epic.epics.append(cls.from_record(child))
        for story in record.get("stories", []):
            epic.stories.append(JsonStory.from_record(story))
        _take_examples(epic.examples, record)
        _take_identity(epic, record)
        return epic


# -- Root node + I/O -----------------------------------------------------------

class JsonParseError(Exception):
    """Raised when a document does not conform to the story-graph.json schema."""


class JsonStoryMap(StoryMap):  # id:cl-47ldde
    """The story map as story-graph.json. render copies a story map into this format and writes it; parse reads the
    text into this map."""

    epic_class = JsonEpic
    increment_class = JsonIncrement

    def render(self, canonical: StoryMap, written: Written = Written()) -> str:
        """canonical as story-graph.json text: copied into a JSON map, which writes itself."""
        return (canonical if isinstance(canonical, JsonStoryMap) else self.copy_of(canonical)).save()

    def save(self) -> str:
        payload: Dict[str, Any] = {
            "description_text": self.description_text,
            "examples": _example_records(self.examples),
            "epics": [epic.as_record() for epic in self.epics],
            "increments": [increment.as_record() for increment in self.increments],
        }
        return json.dumps(payload, indent=2)

    def parse(self, text: str, file: str = "") -> "JsonStoryMap":
        """Read story-graph.json text into this map, and return it."""
        try:
            payload = json.loads(text)
        except json.JSONDecodeError as err:
            raise JsonParseError(f"Not valid JSON: {err}") from err
        self._guard_schema(payload)
        self.description_text = str(payload.get("description_text", "") or "")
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
