/**
 * The explorer tree a mockup page carries, read by the story explorer that draws it.
 */

import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { readExplorerTree, ScreenTree, screensShowingStory } from "./screen-tree.js";

function pageCarrying(text) {
  return {
    querySelector(selector) {
      return selector === "#story-explorer-tree" && text !== null ? { textContent: text } : null;
    },
  };
}

describe("a step of the explorer tree", () => {
  const step = (path) => ({ kind: "step", stepKind: "when", label: "the Customer pays", path });
  const tree = new ScreenTree({ nodes: [], currentStep: { kind: "when", label: "the Customer pays", path: "shop/pay/pay-by-card/step-2" } }, {});

  it("should be current when it is at the running step's path", () => {
    assert.equal(tree._isCurrentStep(step("shop/pay/pay-by-card/step-2")), true);
  });

  it("should not be current when only its kind and words are the running step's", () => {
    assert.equal(tree._isCurrentStep(step("shop/pay/pay-by-cash/step-2")), false);
  });

  it("should not be current when it has no path", () => {
    assert.equal(tree._isCurrentStep(step("")), false);
  });
});

describe("the screens the explorer tree shows a story on", () => {
  const tree = { nodes: [{ kind: "epic", children: [
    { kind: "screen", name: "cart", children: [{ kind: "story", name: "Pay", path: "shop/pay" }] },
    { kind: "screen", name: "receipt", children: [{ kind: "story", name: "Pay", path: "shop/pay" }, { kind: "story", name: "Refund", path: "shop/refund" }] },
    { kind: "screen", name: "till", children: [{ kind: "story", name: "Pay", path: "till/pay" }] },
  ] }] };

  it("should name each screen holding the story at that path, once, in tree order", () => {
    assert.deepEqual(screensShowingStory(tree, "shop/pay"), ["cart", "receipt"]);
  });

  it("should name no screen for a story without a path", () => {
    assert.deepEqual(screensShowingStory(tree, ""), []);
  });
});

describe("a story and a scenario of the explorer tree", () => {
  const played = [];
  const tree = new ScreenTree(
    { nodes: [], currentStory: "shop/pay", currentScenario: "shop/pay/pay-by-card" },
    { onToggle() {}, onStory: (path) => played.push(["story", path]), onScenario: (path, key) => played.push(["scenario", path, key]) },
  );
  const story = { kind: "story", name: "Pay", path: "shop/pay", key: "story:pay/Pay" };
  const scenario = { kind: "scenario", name: "Pay by card", storyName: "Pay", scenarioIndex: 0, path: "shop/pay/pay-by-card", key: "scenario:pay/Pay/Pay by card" };

  it("should be current by the running story's path", () => {
    assert.equal(tree._isCurrent(story), true);
  });

  it("should not be current by its name alone", () => {
    assert.equal(tree._isCurrent({ ...story, path: "till/pay" }), false);
  });

  it("should be current by the running scenario's path", () => {
    assert.equal(tree._isCurrent(scenario), true);
  });

  it("should play a scenario by its path", () => {
    tree._select(scenario, true, () => {});
    assert.deepEqual(played.at(-1), ["scenario", "shop/pay/pay-by-card", "scenario:pay/Pay/Pay by card"]);
  });

  it("should open a story by its path", () => {
    tree._select(story, true, () => {});
    assert.deepEqual(played.at(-1), ["story", "shop/pay"]);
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
