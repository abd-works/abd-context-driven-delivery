/**
 * The explorer tree a mockup page carries, read by the story explorer that draws it.
 */

import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { readExplorerTree, ScreenTree, screensShowingStory, stepIdentitiesOf } from "./screen-tree.js";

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
  const collected = { name: "Another name", scenarios: [{ identity: "sc-cash01", steps: [{ place: 2 }] }, { identity: "sc-card01", steps: [{ place: 1 }, { place: 2 }] }] };
  stepIdentitiesOf(tree).identify(collected);

  it("should give the running step at a tree step's place in the scenario of the same identity the tree step's identity", () => {
    assert.equal(collected.scenarios[1].steps[1].identity, "st-pay001");
  });

  it("should give no identity to a step of a scenario with another identity, whatever its story is called", () => {
    assert.equal(collected.scenarios[0].steps[0].identity, "");
  });
});

describe("the screens the explorer tree shows a story on", () => {
  const tree = { nodes: [{ kind: "epic", children: [
    { kind: "screen", name: "cart", children: [{ kind: "story", name: "Pay", identity: "st-pay000" }] },
    { kind: "screen", name: "receipt", children: [{ kind: "story", name: "Pay", identity: "st-pay000" }, { kind: "story", name: "Refund", identity: "st-rfd000" }] },
    { kind: "screen", name: "till", children: [{ kind: "story", name: "Pay", identity: "st-oth000" }] },
  ] }] };

  it("should name each screen holding the story of that identity, once, in tree order", () => {
    assert.deepEqual(screensShowingStory(tree, "st-pay000"), ["cart", "receipt"]);
  });

  it("should name no screen for a story without an identity", () => {
    assert.deepEqual(screensShowingStory(tree, ""), []);
  });
});

describe("a story and a scenario of the explorer tree", () => {
  const played = [];
  const tree = new ScreenTree(
    { nodes: [], currentStory: "st-pay000", currentScenario: "sc-card01" },
    { onToggle() {}, onStory: (identity) => played.push(["story", identity]), onScenario: (identity, key) => played.push(["scenario", identity, key]) },
  );
  const story = { kind: "story", name: "Pay", identity: "st-pay000", key: "story:pay/Pay" };
  const scenario = { kind: "scenario", name: "Pay by card", storyName: "Pay", scenarioIndex: 0, identity: "sc-card01", key: "scenario:pay/Pay/Pay by card" };

  it("should be current by the running story's identity", () => {
    assert.equal(tree._isCurrent(story), true);
  });

  it("should not be current by its name alone", () => {
    assert.equal(tree._isCurrent({ ...story, identity: "st-oth000" }), false);
  });

  it("should be current by the running scenario's identity", () => {
    assert.equal(tree._isCurrent(scenario), true);
  });

  it("should play a scenario by its identity", () => {
    tree._select(scenario, true, () => {});
    assert.deepEqual(played.at(-1), ["scenario", "sc-card01", "scenario:pay/Pay/Pay by card"]);
  });

  it("should open a story by its identity", () => {
    tree._select(story, true, () => {});
    assert.deepEqual(played.at(-1), ["story", "st-pay000"]);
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
