"""A class model written as JSON is a straight port of the model: every record carries the model's own field names, in
snake_case as the model and the knowledge graph spell them, nested as the model nests them (parameters under their
operation, a relationship on its property, child modules under their module), and it reads back everything it wrote, so
a JSON round trip loses nothing a person wrote in the class model."""

import json
from pathlib import Path

from expects import be_empty, contain, equal, expect, have_key, raise_error
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.clean_engineering.model.base_class_model import Module, UnreadableSource
from cdd_guidance.practices.clean_engineering.model.json.json_class_model import JsonCleanEngineeringModel

BOOKSHOP = Path(__file__).resolve().parent.parent / "fixtures" / "bookshop"


def _keys(record) -> set:
    """Every key a JSON record and the records inside it use."""
    if isinstance(record, dict):
        return set(record) | {key for value in record.values() for key in _keys(value)}
    if isinstance(record, list):
        return {key for value in record for key in _keys(value)}
    return set()


def _class(record: dict, name: str) -> dict:
    return next(oclass for module in record["modules"] for oclass in module["classes"] if oclass["name"] == name)


def _member(oclass: dict, kind: str, name: str) -> dict:
    return next(member for member in oclass[kind] if member["name"] == name)


with description("a class model written as JSON"):
    with before.all:
        practice = CleanEngineering(fidelity="model")
        self.markdown = (BOOKSHOP / "catalogue-model.md").read_text(encoding="utf-8")
        self.text = practice.render("json", self.markdown, source="markdown").content
        self.record = json.loads(self.text)
        self.read_back = JsonCleanEngineeringModel().parse(self.text)
        self.practice = practice

    with it("should spell every field as the model does, in snake_case"):
        expect([key for key in _keys(self.record) if key != key.lower()]).to(be_empty)

    with it("should write a class's order and module path under the model's names"):
        expect(_class(self.record, "Book")).to(have_key("sequential_order"))
        expect(_class(self.record, "Book")).to(have_key("module_path"))

    with it("should write each parameter as a record of its own under its operation"):
        search = _member(_class(self.record, "Catalogue"), "operations", "search")
        expect(search["parameters"]).to(equal([{"name": "word", "sequential_order": 1, "type_hint": "str", "default": ""}]))

    with it("should write an operation's invariants and the calls it makes"):
        search = _member(_class(self.record, "Catalogue"), "operations", "search")
        expect(search["invariants"]).to(equal(["an empty word finds every book"]))
        expect(search["callees"]).to(equal(["[Book](#book-entity).matches"]))

    with it("should write a property's relationship on the property, not on its class"):
        books = _member(_class(self.record, "Catalogue"), "properties", "books")
        expect(books["stereotype"]).to(equal("aggregation"))
        expect(books["relationship"]).to(have_key("kind"))
        expect(_class(self.record, "Catalogue")).not_to(have_key("relationships"))

    with it("should write a property's invariants"):
        isbn = _member(_class(self.record, "Book"), "properties", "isbn")
        expect(isbn["invariants"]).to(equal(["the book's identity"]))

    with context("that is read back"):
        with it("should write the same JSON again"):
            expect(JsonCleanEngineeringModel().render(self.read_back)).to(equal(self.text))

        with it("should write the calls its operations make back to markdown"):
            expect(self.practice.render("markdown", self.text, source="json").content).to(contain("\t-> [Book](#book-entity).matches\n"))

    with context("whose module holds a module of its own"):
        with before.all:
            model = JsonCleanEngineeringModel()
            model.name = "shop"
            outer = Module("ordering", 1)
            outer.modules = [Module("ordering/payment", 1)]
            model.modules = [outer]
            self.nested_text = JsonCleanEngineeringModel().render(model)

        with it("should write the child module under its module"):
            expect(json.loads(self.nested_text)["modules"][0]["modules"][0]["name"]).to(equal("ordering/payment"))

        with it("should read the child module back under its module"):
            read = JsonCleanEngineeringModel().parse(self.nested_text)
            expect([child.name for child in read.modules[0].modules]).to(equal(["ordering/payment"]))

    with context("a JSON document that lists classes without a module"):
        with it("should refuse it, as the model holds classes only in modules"):
            text = json.dumps({"name": "shop", "classes": [{"name": "Cart"}]})
            expect(lambda: JsonCleanEngineeringModel().parse(text)).to(raise_error(UnreadableSource))
