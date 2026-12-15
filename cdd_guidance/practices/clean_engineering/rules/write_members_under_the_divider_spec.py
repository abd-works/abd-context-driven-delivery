"""write-members-under-the-divider, a rule of the Clean Engineering model fidelity: a class card's members stand below
its `------`. Above it a card writes only the class's language and its constructor, the signature named after the
class, so a member line written there, as on a card with no `------` or a factory beside the constructor, is read as no
member, and the graph reports it on its class."""

from expects import equal, expect
from mamba import before, description, it

from harness.graph.rule_fixture import SchemaRuleRun

from cdd_guidance.practices.clean_engineering.rules import BY_SLUG
from cdd_guidance.practices.clean_engineering.rules.rule_examples import FIXTURE_FOLDER, model_document_example_pair, practice_from_files

_RULE = BY_SLUG["write-members-under-the-divider"]


def _hits_on(fixture, name: str) -> list:
    node = next(node for node in fixture.practice.reading.in_graph.nodes("OoadClass") if node.name == name)
    return SchemaRuleRun(_RULE, fixture.context).node_hits(node)


with description("write-members-under-the-divider") as self:
    with description("on a class whose card writes its operations with no `------` above them"):
        with before.all:
            self.fixture = practice_from_files({f"{FIXTURE_FOLDER}/.context/bookshop-model.md": (
                "# bookshop\n\n## **ChangeLog**\n\nThe session's record of every edit.\n\n"
                "+ append(change: NodeChange): NodeChange\n- _write(change: NodeChange): None\n")})

        with it("should report each member line, which no format reads as a member"):
            expect(_hits_on(self.fixture, "ChangeLog")).to(equal([
                "Class 'ChangeLog' writes '+ append(change: NodeChange): NodeChange', '- _write(change: NodeChange): None' "
                "above its card's `------`, where a card writes only its language and its constructor, named after the "
                "class: no format reads them as members. Write `------` above them, and an operation below a `----` "
                "under the properties."]))

    with description("on a class whose card writes its constructor, then its members below `------`"):
        with before.all:
            self.fixture = practice_from_files({f"{FIXTURE_FOLDER}/.context/bookshop-model.md": (
                "# bookshop\n\n## **Ledger**\n\n+ Ledger(owner: str)\n\t// made for one owner\n------\n+ balance: int\n----\n"
                "+ record(entry: str): str\n")})

        with it("should not report the class"):
            expect(_hits_on(self.fixture, "Ledger")).to(equal([]))

    with description("its guidance's examples"):
        with it("should flag faultyAsset and accept repairedAsset"):
            model_document_example_pair(_RULE.slug).check()
