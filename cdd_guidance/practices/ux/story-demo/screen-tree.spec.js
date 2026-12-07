/**
 * The explorer tree a mockup page carries, read by the story explorer that draws it.
 */

import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { readExplorerTree, ScreenTree } from "./screen-tree.js";

function pageCarrying(text) {
  return {
    querySelector(selector) {
      return selector === "#story-explorer-tree" && text !== null ? { textContent: text } : null;
    },
  };
}

describe("a step of the explorer tree", () => {
  const step = (id) => ({ kind: "step", stepKind: "when", label: "the Customer pays", id });
  const tree = new ScreenTree({ nodes: [], currentStep: { kind: "when", label: "the Customer pays", id: "Pay › Pay by card › the Customer pays" } }, {});

  it("should be current when its id is the running step's id", () => {
    assert.equal(tree._isCurrentStep(step("Pay › Pay by card › the Customer pays")), true);
  });

  it("should not be current when only its kind and words are the running step's", () => {
    assert.equal(tree._isCurrentStep(step("Pay › Pay in cash › the Customer pays")), false);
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
