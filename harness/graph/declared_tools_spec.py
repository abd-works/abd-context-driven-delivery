"""The edit tools a kind of persistent node gets by declaring what is edited: its fields, its links, the kinds it adds
under it and the kinds it moves under, with no tool written by hand (card beaf0683a530)."""

import functools
import inspect
from pathlib import Path
from typing import get_type_hints

from expects import be, contain, equal, expect, have_keys
from mamba import before, context, description, it

from cdd_guidance.practices.bdd.model.nodes import Description, Observation
from cdd_guidance.practices.clean_engineering.model.base_class_model import OoadClass
from cdd_guidance.practices.clean_engineering.reading.graph_reading import GraphReading
from cdd_guidance.practices.ddd.model.building_blocks import DomainClass, DomainEvent
from cdd_guidance.practices.ddd.model.nodes import Aggregate
from cdd_guidance.practices.ddd.reading.graph_reading import DddReading
from cdd_guidance.practices.ux.model.graph_reading import UxReading
from cdd_guidance.practices.ux.model.nodes import Control, Interaction, NavComponent, Screen, Transition
from cdd_guidance.practices.stories.model.graph_reading import StoriesReading
from cdd_guidance.practices.stories.model.story_map import CellLinks, Example, Increment, Step, StoryNode
from cdd_guidance.practices.stories.model.term_links import ModelLinks

from harness.agent_tools.agent_tools import ToolsetMembers
from harness.agent_tools.parameter_schema import ParameterSchema
from harness.graph.declared_kinds_spec_support import asked_by
from harness.graph.fixtures.declared_kinds.shelf_kinds import Shelf
from harness.graph.kind_schema import KindSchema
from harness.graph.node_links import JoinedLinks, links_written_as
from harness.graph.persistent_node import PersistentNode
from harness.guidance.written_blocks import WrittenBlocks
from harness.mcp.mcp_annotations import mcp

_UX_KINDS = (Screen, Control, Interaction, Transition, NavComponent)


def _every_kind(kind: type) -> list[type]:
    """kind and every class of it."""
    return [kind, *(each for sub in kind.__subclasses__() for each in _every_kind(sub))]
_DECLARED = {"edit_field", "link", "unlink", "relink", "move_under", "move_before", "move_after", "remove", "new_drawer", "new_price_tag", "new_bookend"}


class _PlainShelf(Shelf):
    """A shelf of one format, which declares nothing more."""


class _OwnToolShelf(Shelf):
    """A shelf that writes one of its declared tools itself."""

    editable_fields = {"label": str}

    def edit_field(self, field: str, text: str) -> str:
        return f"{field} is {text}"


with description("a kind of persistent node that declares what is edited of it"):
    with it("should have a tool for each edit it declares"):
        expect(_DECLARED - ToolsetMembers.of(Shelf).tool_names).to(equal(set()))

    with it("should have the server serve each of them"):
        expect([name for name in _DECLARED if not mcp.annotates(getattr(Shelf, name))]).to(equal([]))

    with it("should give a format's class of it the same tools"):
        expect(_PlainShelf.new_drawer).to(be(Shelf.new_drawer))

    with it("should keep a tool it writes itself"):
        expect(_OwnToolShelf.edit_field(None, "label", "Poetry")).to(equal("label is Poetry"))

    with it("should name each tool as the change log replays it by"):
        expect({name: getattr(Shelf, name).__name__ for name in _DECLARED}).to(equal({name: name for name in _DECLARED}))

    with context("whose new child takes fields"):
        with before.all:
            self.schema = ParameterSchema(Shelf.new_price_tag).json_schema

        with it("should take its name, each field and the place it goes before"):
            expect(list(self.schema["properties"])).to(equal(["name", "currency", "amounts", "before"]))

        with it("should need its name alone"):
            expect(self.schema["required"]).to(equal(["name"]))

        with it("should take a field that holds text as text"):
            expect(self.schema["properties"]["currency"]).to(have_keys(type="string"))

        with it("should add it with the fields given"):
            expect(asked_by(Shelf, "new_price_tag", "Spring", amounts={"book": 3}, before="shelf/drawer")).to(equal(("PriceTag", "Spring", "shelf/drawer", {"amounts": {"book": 3}})))

        with it("should add it last, with no field, when only its name is given"):
            expect(asked_by(Shelf, "new_price_tag", "Spring")).to(equal(("PriceTag", "Spring", "", {})))

    with context("whose new child cannot go without a field, as a background without its givens"):
        with before.all:
            self.needed = ParameterSchema(Shelf.new_bookend).json_schema

        with it("should need that field beside its name, so no call, schema or page adds it by its name alone"):
            expect(self.needed["required"]).to(equal(["name", "weight"]))

        with it("should add it with that field"):
            expect(asked_by(Shelf, "new_bookend", "Left", 2)).to(equal(("Bookend", "Left", "", {"weight": 2})))

    with it("should move under the node at the path given"):
        expect(asked_by(Shelf, "move_under", "bookcase/poetry", before="bookcase/poetry/shelf-2")).to(equal(("the node at bookcase/poetry", "bookcase/poetry/shelf-2")))

    with it("should edit a field by its name and its text"):
        expect(asked_by(Shelf, "edit_field", "label", "Poetry")).to(equal(("label", "Poetry")))

    with it("should link, unlink and relink by the relation and the paths given"):
        expect((asked_by(Shelf, "link", "shows", "a"), asked_by(Shelf, "unlink", "shows", "a"), asked_by(Shelf, "relink", "shows", "a", "b"))).to(equal((("shows", "a"), ("shows", "a"), ("shows", "a", "b"))))

    with it("should move before another node of its kind under the same parent"):
        expect(asked_by(Shelf, "move_before", "the shelf at bookcase/poetry/shelf-2")).to(equal(("the shelf at bookcase/poetry/shelf-2",)))

    with it("should move after another node of its kind under the same parent, in one edit where a page sent two moves"):
        expect(asked_by(Shelf, "move_after", "the shelf at bookcase/poetry/shelf-2")).to(equal(("the shelf at bookcase/poetry/shelf-2",)))

    with it("should give move_after, once from the base, to a kind whose move_before is written by hand: a story's, an aggregate's and a class's"):
        expect({kind.__name__: ("move_after" in ToolsetMembers.of(kind).tool_names, mcp.annotates(kind.move_after)) for kind in (StoryNode, Aggregate, OoadClass)}).to(
            equal({"StoryNode": (True, True), "Aggregate": (True, True), "OoadClass": (True, True)}))

    with it("should take the node an aggregate and a class move after as one of their own kind, and answer what their move_before answers"):
        expect({kind.__name__: (inspect.signature(kind.move_after).parameters["other"].annotation.__qualname__, get_type_hints(kind.move_after)["return"] is get_type_hints(kind.move_before)["return"]) for kind in (Aggregate, OoadClass)}).to(
            equal({"Aggregate": ("Aggregate", True), "OoadClass": ("OoadClass", True)}))

    # Issue 302: move_after answered a name its kind's move_before gives as text, which the tool's own module could not
    # resolve, so the server read no hints and handed the node to move after on as the dict the call named it by.
    with it("should resolve every hint of move_after on a kind whose move_before is written by hand, in that kind's module"):
        expect({kind.__name__: get_type_hints(kind.move_after)["other"].__name__ for kind in (StoryNode, Aggregate, OoadClass)}).to(
            equal({"StoryNode": "StoryNode", "Aggregate": "Aggregate", "OoadClass": "OoadClass"}))

    with it("should take the node it moves before as one of its own kind"):
        expect(inspect.signature(Shelf.move_before).parameters["other"].annotation).to(be(Shelf))

    with it("should keep the kind of the node it moves before through a wrapper made with functools.wraps, as an edit's logging is"):
        wrapped = functools.wraps(Shelf.move_before)(lambda *arguments, **named: None)
        expect(get_type_hints(wrapped)["other"]).to(be(Shelf))

    with it("should remove the node it is called on"):
        expect(asked_by(Shelf, "remove")).to(equal(()))

    with context("described from what it declares"):
        with it("should name its fields, and how one that holds no text is written"):
            expect(Shelf.edit_field.__doc__).to(contain("width or label", "width is written as a JSON number"))

        with it("should say what it adds of a tool besides"):
            expect(Shelf.edit_field.__doc__).to(contain("The label is what a customer reads."))

        with it("should name the kind a new child is and the kind it goes under"):
            expect(Shelf.new_price_tag.__doc__).to(contain("Add a price tag called name to this shelf"))
            expect(Shelf.move_under.__doc__).to(contain("under the bookcase at the path parent"))

        with it("should name the kind of node it moves among and the kind that holds them"):
            expect(Shelf.move_before.__doc__).to(contain("just before other, a shelf of the same bookcase"))


with description("a kind of persistent node whose links its practice's schema declares"):
    with it("should have a tool to link, unlink and relink each"):
        expect({"link", "unlink", "relink"} - ToolsetMembers.of(Observation).tool_names).to(equal(set()))

    with it("should name the relation its type's written block declares"):
        expect(Description.link.__doc__).to(contain("by relation, one of alignsWith"))


with description("the kinds of Stories, whose links the Stories schema declares"):
    with it("should read each relation from the written block of its type"):
        expect(KindSchema(Example).written()).to(equal({"demonstrates": "ModelLinks()", "refersTo": "CellLinks()"}))
        expect(KindSchema(Increment).written()).to(equal({"retires": "JoinedLinks()"}))
        expect(KindSchema(Step).written()).to(equal({"names": "ModelLinks()"}))

    with it("should write each by the writer the schema names, which holds its links in no field"):
        writers = {writer.__name__: writer for writer in StoriesReading.link_writers}
        written = [links_written_as(relation, how, writers) for kind in (Example, Increment, Step) for relation, how in KindSchema(kind).written().items()]
        expect([(type(links), links.relation, links.fact) for links in written]).to(equal([
            (ModelLinks, "demonstrates", ""), (CellLinks, "refersTo", ""), (JoinedLinks, "retires", ""), (ModelLinks, "names", "")]))

    with it("should keep a tool to link, unlink and relink each"):
        expect({kind.__name__: {"link", "unlink", "relink"} - ToolsetMembers.of(kind).tool_names for kind in (Example, Increment, Step)}).to(
            equal({"Example": set(), "Increment": set(), "Step": set()}))
        expect(Example.link.__doc__).to(contain("demonstrates or refersTo"))


with description("the kinds of UX, whose links the UX schema declares"):
    with it("should read each relation its link tools edit from the written block of its type"):
        expect({kind.__name__: list(KindSchema(kind).written()) for kind in _UX_KINDS}).to(equal({
            "Screen": ["domain_terms", "shows", "shows_scenarios", "showsSteps", "chrome_of"],
            "Control": ["shows", "shows_scenarios", "showsSteps", "bound_property"],
            "Interaction": ["destination"],
            "Transition": ["from_screen", "to_screen"],
            "NavComponent": ["destinations"]}))

    with it("should write each link its files hold by the writer the schema names, with the field that holds it"):
        writers = UxReading.link_writers
        written = [(type(links).__name__, links.relation, links.fact or getattr(links, "attribute", ""))
                   for relation, how in WrittenBlocks.beside(Path(inspect.getfile(Interaction)).parent).of("interaction").items()
                   for links in (links_written_as(relation, how, {writer.__name__: writer for writer in writers}),)]
        expect(written).to(equal([("ScreenLinks", "destination", "destination"), ("PairLinks", "when", "pair"), ("PairLinks", "thens", "pair")]))

    with it("should leave the interaction's pair to the tool that sets it whole"):
        expect(Interaction.link.__doc__).to(contain("one of destination, after"))


with description("the kinds of DDD and Clean Engineering, whose links their schemas declare"):
    with it("should read each relation its link tools edit from the written block of its type, a class's dependencies first"):
        expect({kind.__name__: list(KindSchema(kind).written()) for kind in (OoadClass, DomainClass, DomainEvent, Aggregate)}).to(equal({
            "OoadClass": ["dependsOn"],
            "DomainClass": ["dependsOn", "associates", "accesses", "worksOn", "creates", "judges"],
            "DomainEvent": ["consumers"],
            "Aggregate": ["mappedTo"]}))

    with it("should write each by the writer the schema names, from the reading of its practice or of the practice it extends"):
        writers = {writer.__name__: writer for writer in (*DddReading.link_writers, *GraphReading.link_writers)}
        written = {relation: type(links_written_as(relation, how, writers)).__name__ for relation, how in KindSchema(DomainClass).written().items()}
        expect(written).to(equal({"dependsOn": "DependencyLinks", "associates": "AssociatedEntities", "accesses": "KeptRoot",
                                  "worksOn": "WorkedOnAggregates", "creates": "CreatedRoot", "judges": "JudgedObject"}))

    with it("should name in a domain class's link tools the kind of block that writes each link"):
        expect(DomainClass.link.__doc__).to(contain("one of dependsOn, and associates on an entity root or entity only, and accesses on a repository only"))


with description("every kind of persistent node"):
    with it("should declare no links of its own, its practice's schema declaring each"):
        expect([kind.__name__ for kind in _every_kind(PersistentNode) if "editable_links" in vars(kind)]).to(equal([]))


with description("a kind of persistent node that edits two types, one of which writes a link the other does not"):
    with it("should name that link in its link tools as the one type's only"):
        expect(Control.link.__doc__).to(contain("shows_scenarios or showsSteps, and bound_property on a story demo control only"))


with description("a kind of persistent node that declares nothing edited"):
    with it("should have none of those tools"):
        expect([name for name in _DECLARED if hasattr(PersistentNode, name)]).to(equal([]))


with description("the place every add of a child is given"):
    with context("of a child its kind adds by a declared tool, as a bounded context's aggregate"):
        with it("should take the sibling it goes before last, marked as its place"):
            from cdd_guidance.practices.ddd.model.nodes import BoundedContext
            from harness.annotations.placed import Placed
            from harness.graph.declared_tools import PLACING

            expect([list(inspect.signature(BoundedContext.new_aggregate).parameters)[-1], Placed.by(BoundedContext.new_aggregate)]).to(equal([PLACING, PLACING]))

    with context("of a child its kind adds by a body written by hand, which hands the child back to the base, as an epic's story"):
        with it("should take the sibling it goes before after the body's own arguments, marked as its place"):
            from cdd_guidance.practices.stories.model.story_map import Epic
            from harness.annotations.placed import Placed
            from harness.graph.declared_tools import PLACING

            expect([list(inspect.signature(Epic.new_story).parameters), Placed.by(Epic.new_story)]).to(equal([["self", "name", "actor", "kind", PLACING], PLACING]))

        with it("should take the place of a story map's increment too, as it takes an epic's"):
            from cdd_guidance.practices.stories.model.story_map import StoryMap
            from harness.annotations.placed import Placed
            from harness.graph.declared_tools import PLACING

            expect([list(inspect.signature(StoryMap.new_increment).parameters), Placed.by(StoryMap.new_increment)]).to(equal([["self", "name", PLACING], PLACING]))

        with it("should answer what the kind saves the child as, its story map"):
            from cdd_guidance.practices.stories.model.story_map import Epic, StoryMap

            expect(get_type_hints(inspect.unwrap(Epic.new_story))["return"]).to(be(StoryMap))
