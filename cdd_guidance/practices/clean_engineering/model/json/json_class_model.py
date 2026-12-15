"""JSON channel for the CleanEngineering model.

A JSON class model is a straight port of the model: each record is what the model's own ``as_record`` writes, under the
model's field names, nested as the model nests them (child modules under their module, parameters under their operation,
a property's relationship on the property), and it reads back everything it writes."""
from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from cdd_guidance.practices.clean_engineering.model.base_class_model import (
    CleanEngineeringModel,
    Module,
    OoadClass,
    UnreadableSource,
)
from cdd_guidance.practices.clean_engineering.model.concepts import gather_concepts
from cdd_guidance.practices.clean_engineering.model.field_types import Relationship
from cdd_guidance.practices.clean_engineering.model.operation import Operation, Parameter
from cdd_guidance.practices.clean_engineering.model.property import Invariant, Property
from harness.guidance.link_target import LinkTarget
from harness.guidance.practice_formats import Written

# One object of a JSON model document as the decoder gives it: the model, a module, a class, a member, a parameter, or
# a relationship, each keyed by the names `as_record` writes.
JsonRecord = Dict[str, Any]


def _invariants(record: JsonRecord) -> List[Invariant]:
    """The invariants a member record lists, in their order."""
    return [Invariant(text, order) for order, text in enumerate(record["invariants"], 1)]


class JsonRelationship(Relationship):
    @classmethod
    def from_record(cls, record: JsonRecord) -> "JsonRelationship":
        return cls(
            target=record["target"],
            kind=record["kind"],
            cardinality=record["cardinality"],
            description=record["description"],
            sequential_order=record["sequential_order"],
            label=record["label"],
            details=dict(record["details"]),
        )


class JsonParameter(Parameter):
    @classmethod
    def from_record(cls, record: JsonRecord) -> "JsonParameter":
        # A record written before parameters kept their defaults has none.
        return cls(record["name"], record["sequential_order"], record["type_hint"], record.get("default", ""))


class JsonProperty(Property):
    @classmethod
    def from_record(cls, record: JsonRecord) -> "JsonProperty":
        loaded = cls(record["name"], record["sequential_order"], record["type_hint"])
        loaded.description = record["description"]
        loaded.access = record["access"]
        loaded.stereotype = record["stereotype"]
        loaded.cardinality = record["cardinality"]
        loaded.origin = record["origin"]
        loaded.is_static = record["is_static"]
        loaded.invariants = _invariants(record)
        loaded.callees = list(record["callees"])
        loaded.relationship = JsonRelationship.from_record(record["relationship"]) if record["relationship"] else None
        return loaded


class JsonOperation(Operation):
    @classmethod
    def from_record(cls, record: JsonRecord) -> "JsonOperation":
        loaded = cls(record["name"], record["sequential_order"], record["return_type"])
        loaded.parameters = [JsonParameter.from_record(parameter) for parameter in record["parameters"]]
        loaded.description = record["description"]
        loaded.is_static = record["is_static"]
        loaded.invariants = _invariants(record)
        loaded.callees = list(record["callees"])
        return loaded


def _concept_of(record: JsonRecord) -> Optional[str]:
    """The name of the concept a member's record says it serves; an empty name for a member written outside every
    group after one, and none for the class's identity. A record written before members could stand outside every
    group says nothing of it, and serves as identity."""
    return record["concept"] or ("" if record.get("outside_groups") else None)


class JsonOoadClass(OoadClass):
    def load_property(self, source: Property) -> JsonProperty:
        loaded = JsonProperty(name=source.name)
        loaded.update_self(source)
        return loaded

    def load_operation(self, source: Operation) -> JsonOperation:
        loaded = JsonOperation(name=source.name)
        loaded.update_self(source)
        return loaded

    @classmethod
    def from_record(cls, record: JsonRecord) -> "JsonOoadClass":
        loaded = cls(record["name"], record["sequential_order"], record["intent"])
        loaded.stereotypes = list(record["stereotypes"])
        loaded.module_path = list(record["module_path"])
        loaded.bases = list(record["bases"])
        loaded.invariants = list(record["invariants"])
        loaded.collaborators = list(record["collaborators"])
        loaded.dependencies = [JsonRelationship.from_record(item) for item in record["dependencies"]]
        loaded.node_place = LinkTarget.from_record(record["place"]) if record["place"] else None
        loaded.node_path = str(record.get("path", ""))
        members = [(JsonProperty.from_record(item), _concept_of(item)) for item in record["properties"]]
        members.extend((JsonOperation.from_record(item), _concept_of(item)) for item in record["operations"])
        loaded.properties = [member for member, _name in members if isinstance(member, JsonProperty)]
        loaded.operations = [member for member, _name in members if isinstance(member, JsonOperation)]
        gather_concepts(loaded, members)
        return loaded

    def render(self) -> str:
        return json.dumps(self.as_record(), indent=2)


class JsonModule(Module):
    class_type = JsonOoadClass

    @classmethod
    def from_record(cls, record: JsonRecord) -> "JsonModule":
        loaded = cls(record["name"], record["sequential_order"])
        loaded.description = record["description"]
        loaded.language = record["language"]
        loaded.seam = record["seam"]
        loaded.seam_terms = list(record["seam_terms"])
        loaded.dependencies = list(record["dependencies"])
        loaded.constraint = record["constraint"]
        loaded.node_place = LinkTarget.from_record(record["place"]) if record["place"] else None
        loaded.node_path = str(record.get("path", ""))
        loaded.modules = [JsonModule.from_record(module) for module in record["modules"]]
        loaded.classes = [JsonOoadClass.from_record(oclass) for oclass in record["classes"]]
        return loaded

    def render(self) -> str:
        return json.dumps(self.as_record(), indent=2)


class JsonCleanEngineeringModel(CleanEngineeringModel):
    module_type = JsonModule

    def parse(self, text: str, file: str = "") -> "JsonCleanEngineeringModel":
        """Read a JSON model document into this model's own modules, and return it."""
        return self.take_record(self._decoded(text))

    def _decoded(self, text: str) -> JsonRecord:
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            raise UnreadableSource(f"Invalid JSON: {exc}") from exc

    def take_record(self, record: JsonRecord) -> "JsonCleanEngineeringModel":
        """Become the model a JSON model document holds: its name and its modules, each record as the model writes it
        (``as_record``). The model holds its classes only in modules, so a document without modules is refused."""
        if "modules" not in record:
            raise UnreadableSource("A JSON class model holds its classes in modules: it must contain a 'modules' key")
        try:
            self.name = record["name"]
            self.modules = [JsonModule.from_record(module) for module in record["modules"]]
        except KeyError as missing:
            raise UnreadableSource(f"A JSON class model record is missing {missing}") from missing
        return self

    def render(self, canonical: CleanEngineeringModel, written: Written = Written()) -> str:
        if canonical is not self:
            self.translate_from(canonical)
        return json.dumps(self.as_record(), indent=2)
