/**
 * The explorer tree a mockup page carries, read by the story explorer that draws it.
 */

import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { readExplorerTree, ScreenTree, stepIdentitiesOf } from "./screen-tree.js";

function pageCarrying(text) {
  return {
    querySelector(selector) {
      return selector === "#story-explorer-tree" && text !== null ? { textContent: text } : null;
    },
  };
}

describe("a step of the explorer tree", () => {
  const step = (scenarioIdentity, place, identity = "") => ({ kind: "step", stepKind: "when", label: "the Customer pays", scenarioIdentity, place, identity });
  const tree = new ScreenTree({ nodes: [], currentStep: { kind: "when", label: "the Customer pays", scenarioIdentity: "sc-card01", place: 2, identity: "st-pay001" } }, {});

  it("should be current when it is the running step's place in the same scenario", () => {
    assert.equal(tree._isCurrentStep(step("sc-card01", 2)), true);
  });

  it("should be current when it carries the running step's own identity", () => {
    assert.equal(tree._isCurrentStep(step("", 0, "st-pay001")), true);
  });

  it("should not be current when only its kind and words are the running step's", () => {
    assert.equal(tree._isCurrentStep(step("sc-cash01", 2)), false);
  });
});

describe("the identities an explorer tree gives a story's scenarios", () => {
  const tree = { nodes: [{ kind: "screen", name: "pay", children: [{ kind: "story", name: "Pay", children: [
    { kind: "scenario", name: "Pay by card", storyName: "Pay", scenarioIndex: 1, identity: "sc-card01", children: [
      { kind: "step", storyName: "Pay", scenarioIndex: 1, scenarioIdentity: "sc-card01", place: 2, identity: "st-pay001" },
    ] },
  ] }] }] };
  const collected = { name: "Pay", scenarios: [{ steps: [] }, { steps: [{ place: 1 }, { place: 2 }] }] };
  stepIdentitiesOf(tree).identify(collected);

  it("should give the running scenario at the tree scenario's index the tree scenario's identity", () => {
    assert.equal(collected.scenarios[1].identity, "sc-card01");
  });

  it("should give the running step at a tree step's place the tree step's identity", () => {
    assert.equal(collected.scenarios[1].steps[1].identity, "st-pay001");
  });
});

describe("the explorer tree a mockup page carries", () => {
  describe("that the UX map wrote", () => {
    it("should give the explorer the nodes it draws", () => {
      const tree = readExplorerTree(pageCarrying('{"nodes":[{"kind":"screen","name":"cart"}],"screenKeys":{}}'));
      assert.deepEqual(tree.nodes, [{ kind: "screen", name: "cart" }]);
    });

    it("should give the explorer the keys that open each screen", () => {
      const tree = readExplorerTree(pageCarrying('{"nodes":[],"screenKeys":{"cart":["epic:Order","screen:Order//cart"]}}'));
      assert.deepEqual(tree.screenKeys.cart, ["epic:Order", "screen:Order//cart"]);
    });
  });

  describe("that is not JSON", () => {
    it("should raise rather than draw an empty explorer", () => {
      assert.throws(() => readExplorerTree(pageCarrying("{not json")), SyntaxError);
    });
  });

  describe("that the page does not carry", () => {
    it("should raise, naming the tree the page lacks", () => {
      assert.throws(() => readExplorerTree(pageCarrying(null)), /story-explorer-tree/);
    });
  });
});
