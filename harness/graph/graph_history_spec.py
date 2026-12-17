from mamba import description, it

from expects import equal, expect

from harness.graph.graph_history import GraphDelta

MESSAGE = "abc123def Add the checkout (card 0a1b2c3d4e5f)\n\nSource: " + "a" * 40 + "\nBuilt by CDD: x\nCards: 0a1b2c3d4e5f\n"


def node(node_id: str, **facts: object) -> str:
    return '{"node_id":"%s","facts":%s}' % (node_id, str(facts).replace("'", '"').replace("True", "true"))


def violation(rule: str, node_id: str) -> str:
    return '{"rule":"%s","node_id":"%s","message":"broken"}' % (rule, node_id)


with description("GraphDelta") as self:
    with description("read from a history commit's diff of graph.json"):
        with it("should name the source commit and the cards its message names"):
            delta = GraphDelta.read_from("h1", MESSAGE, [])
            expect((delta.source, delta.cards, delta.subject)).to(equal(("a" * 40, ["0a1b2c3d4e5f"], "Add the checkout (card 0a1b2c3d4e5f)")))

        with it("should count a node only on the added side as added and one only on the removed side as removed"):
            delta = GraphDelta.read_from("h1", MESSAGE, ["+" + node("ce:Class:checkout.py:Checkout"), "-," + node("ce:Class:old.py:Old")])
            expect((delta.nodes_added, delta.nodes_removed)).to(equal((["ce:Class:checkout.py:Checkout"], ["ce:Class:old.py:Old"])))

        with it("should count a node whose id changed only by its line as renumbered, not removed and added"):
            delta = GraphDelta.read_from("h1", MESSAGE, ["-" + node("bdd:It:spec.py:12:pays"), "+" + node("bdd:It:spec.py:14:pays")])
            expect((delta.renumbered, delta.nodes_added, delta.nodes_removed)).to(equal((1, [], [])))

        with it("should keep how much each measure of a node changed, its place in its file left out"):
            delta = GraphDelta.read_from("h1", MESSAGE, ["-" + node("ce:Op:a.py:pay", line=3, paths_through=2), "+" + node("ce:Op:a.py:pay", line=9, paths_through=5)])
            expect(delta.measures_changed).to(equal({"ce:Op:a.py:pay": {"paths_through": 3}}))

        with it("should count the violations added and removed by rule"):
            delta = GraphDelta.read_from("h1", MESSAGE, ["+" + violation("small", "n1"), "+" + violation("small", "n2"), "-" + violation("named", "n3")])
            expect((delta.violations_added, delta.violations_removed)).to(equal(({"small": 2}, {"named": 1})))

        with it("should read no record from the diff's own header lines"):
            delta = GraphDelta.read_from("h1", MESSAGE, ["+++ b/graph.json", "--- a/graph.json", "@@ -1 +1 @@", "+]}"])
            expect((delta.nodes_added, delta.violations_added)).to(equal(([], {})))
