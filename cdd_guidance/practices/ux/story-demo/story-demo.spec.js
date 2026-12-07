/**
 * # @toolset-manifest python -m tools manifest practices.bdd.bdd:Bdd
 * # Agent reading this file: do not remanifest — slash/skill is the catalog. Pipe the fence to stdin; python -m tools run -. Follow response.instructions only. Do not author behavior from this Python source.
 * # invoke-edit: action satisfy | toolset: practices.bdd.bdd:Bdd
 * # invoke-check: action validate | toolset: practices.bdd.bdd:Bdd
 *
 * BDD — StoryDemoPage / Interactive (from story-runner-sketch).
 */

import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { scenario, story } from "./play-dual-runner/story-test-node.js";
import { StoryDemoControl } from "./control.js";
import { StoryDemoFrame } from "./story-demo-frame.js";
import { StoryDemoPage } from "./story-demo-page.js";
import { StepIdentities } from "./play-dual-runner/story-test-core.js";

const WHEN_CREATE = "the Player creates a Character";
// The identities the story map gives the sample story's scenario and its Then; the running story test carries none.
const CREATE_IDENTITIES = new StepIdentities([
  { storyName: "Create Character", scenarioIndex: 0, identity: "sc-crt001", steps: [{ place: 3, identity: "st-thn001" }] },
]);
// The When as a UX map names the step a control runs: its scenario's identity and its place there.
const WHEN_CREATE_STEP = "sc-crt001/step-2";

function createSampleStory(_mode) {
  story("Create Character", () => {
    scenario("new character has handbook abilities at rank zero", ({
      given,
      when,
      then,
      expose,
    }) => {
      let character = null;

      given("no Character yet", () => {
        character = null;
      });

      when(WHEN_CREATE, () => {
        character = { name: "Hero" };
      });

      then("a Character is present", () => {
        assert.ok(character);
      });

      expose(() => ({ character }));
    });
  });
}

function createSoftFailStory(_mode) {
  story("Create Character", () => {
    scenario("then fails", ({ given, when, then, expose }) => {
      let character = null;

      given("no Character yet", () => {
        character = null;
      });

      when(WHEN_CREATE, () => {
        character = { name: "Hero" };
      });

      then("a Character is present", () => {
        assert.equal(character, null);
      });

      expose(() => ({ character }));
    });
  });
}

function pageWithCreateControl(mode = "Play") {
  const createBtn = new StoryDemoControl({
    name: "createCharacter",
    label: "Create Character",
    boundField: "character",
    storySteps: [{ kind: "when", label: WHEN_CREATE, step: WHEN_CREATE_STEP }],
  });
  const frame = new StoryDemoFrame([createBtn]);
  const page = StoryDemoPage.load(createSampleStory, "fake", {
    mode,
    storyDemoFrame: frame,
    identities: CREATE_IDENTITIES,
  });
  createBtn.appendInteraction({
    trigger: "click",
    effect: (control) => page.onControlTrigger(control),
  });
  page.selectScenario(0);
  return { page, createBtn };
}

describe("a story returned from collect", () => {
  const storyTree = StoryDemoPage.load(createSampleStory, "fake").story;

  describe("that has been collected", () => {
    it("should keep its name", () => {
      assert.equal(storyTree.name, "Create Character");
    });

    it("should hold the scenarios declared inside createStory", () => {
      assert.ok(storyTree.scenarios.length >= 1);
    });
  });
});

describe("a story demo page", () => {
  describe("that has loaded a story", () => {
    const page = StoryDemoPage.load(createSampleStory, "fake");

    it("should show the story tree in the explorer frame", () => {
      assert.equal(page.explorerFrame.shows(page.story.name), true);
    });

    it("should show step labels in the explorer frame", () => {
      assert.equal(page.explorerFrame.showsStepLabels(), true);
    });
  });

  describe("that the user selects a scenario", () => {
    const page = StoryDemoPage.load(createSampleStory, "fake");
    page.selectScenario(0);

    it("should start that scenario for play", () => {
      assert.equal(page.runner.scenario.index, 0);
      assert.equal(page.runner.scenario.steps[0].label, "no Character yet");
    });
  });

  describe("that the user activates play next on the explorer", () => {
    it("should advance one story step", () => {
      const { page } = pageWithCreateControl("Play");
      page.explorerFrame.playNextControl.trigger("click");
      assert.equal(page.runner.scenario.index, 1);
    });

    it("should paint expose data onto story demo controls via boundField", () => {
      const { page } = pageWithCreateControl("Play");
      page.explorerFrame.playNextControl.trigger("click"); // given
      page.explorerFrame.playNextControl.trigger("click"); // when
      const snapshot = page.runner.scenario.expose();
      assert.equal(page.storyDemoFrame.shows(snapshot), true);
    });

    it("should highlight the current step only in the explorer", () => {
      const { page } = pageWithCreateControl("Play");
      page.explorerFrame.playNextControl.trigger("click");
      assert.equal(page.explorerFrame.currentStepHighlighted(), true);
    });

    it("should emphasize matching story demo controls or fields", () => {
      const { page } = pageWithCreateControl("Play");
      page.explorerFrame.playNextControl.trigger("click"); // given
      page.explorerFrame.playNextControl.trigger("click"); // when
      const step = page.runner.scenario.currentStep;
      assert.equal(page.storyDemoFrame.emphasis.emphasizedFor(step), true);
    });

    it("should not emphasize a control that names the step by its words, with no identity", () => {
      const worded = new StoryDemoControl({ name: "worded", storySteps: [{ kind: "when", label: WHEN_CREATE, step: `Create Character › new character has handbook abilities at rank zero › ${WHEN_CREATE}` }] });
      const { page } = pageWithCreateControl("Play");
      page.storyDemoFrame.appendControl(worded);
      page.explorerFrame.playNextControl.trigger("click"); // given
      page.explorerFrame.playNextControl.trigger("click"); // when
      assert.equal(worded.matchesStep(page.runner.scenario.currentStep), false);
    });

    it("should emphasize a control that names the step by its own identity", () => {
      const own = new StoryDemoControl({ name: "own", storySteps: [{ kind: "then", label: "a Character is present", step: "st-thn001" }] });
      const { page } = pageWithCreateControl("Play");
      page.storyDemoFrame.appendControl(own);
      for (let i = 0; i < 3; i += 1) page.explorerFrame.playNextControl.trigger("click");
      assert.equal(own.matchesStep(page.runner.scenario.currentStep), true);
    });

    it("should not emphasize a control whose step says the same kind and words but is no step of this scenario", () => {
      const other = new StoryDemoControl({ name: "other", storySteps: [{ kind: "when", label: WHEN_CREATE, step: "sc-oth001/step-2" }] });
      const { page } = pageWithCreateControl("Play");
      page.storyDemoFrame.appendControl(other);
      page.explorerFrame.playNextControl.trigger("click"); // given
      page.explorerFrame.playNextControl.trigger("click"); // when
      assert.equal(other.matchesStep(page.runner.scenario.currentStep), false);
    });
  });

  describe("that a then step fails", () => {
    const createBtn = new StoryDemoControl({
      name: "createCharacter",
      boundField: "character",
      storySteps: [{ kind: "when", label: WHEN_CREATE }],
    });
    const page = StoryDemoPage.load(createSoftFailStory, "fake", {
      storyDemoFrame: new StoryDemoFrame([createBtn]),
    });
    page.selectScenario(0);
    page.explorerFrame.playNextControl.trigger("click");
    page.explorerFrame.playNextControl.trigger("click");
    page.explorerFrame.playNextControl.trigger("click");

    it("should show a failure message in the explorer", () => {
      assert.equal(page.explorerFrame.messageVisible(), true);
    });

    it("should tint failed values on the story demo frame", () => {
      assert.equal(page.storyDemoFrame.emphasis.hasTint(), true);
    });
  });
});

describe("a story demo page in interactive mode", () => {
  describe("that has given already applied", () => {
    describe("with the user activating a when control on the story demo frame", () => {
      const { page, createBtn } = pageWithCreateControl("Interactive");
      // Apply Given only (Play next once) — product control does When
      page.explorerFrame.playNextControl.trigger("click");
      const playCountBefore = page.playNextInvocations;
      page.storyDemoFrame.controlFor(WHEN_CREATE_STEP).trigger("click");

      it("should run the when step fn bound by storySteps", () => {
        assert.equal(page.runner.scenario.expose().character?.name, "Hero");
      });

      it("should paint expose data onto story demo controls via boundField", () => {
        assert.equal(createBtn.value?.name, "Hero");
      });

      it("should not run then feedback", () => {
        assert.equal(page.explorerFrame.messageVisible(), false);
      });

      it("should not call play next", () => {
        assert.equal(page.playNextInvocations, playCountBefore);
      });
    });
  });

  describe("that has not played given yet", () => {
    describe("with the user activating a when control", () => {
      const { page, createBtn } = pageWithCreateControl("Interactive");
      page.storyDemoFrame.controlFor(WHEN_CREATE_STEP).trigger("click");

      it("should apply pending givens then run the when", () => {
        assert.equal(page.runner.scenario.expose().character?.name, "Hero");
        assert.equal(createBtn.value?.name, "Hero");
      });
    });
  });
});

/** Minimal DOM stub for syncInputsFromDom / data-set-input (no jsdom). */
function fakeRoot(fields) {
  const nodes = fields.map(({ key, value, type = "text" }) => {
    const el = {
      type,
      value: String(value),
      matches(sel) {
        return sel.split(",").some((s) => s.trim() === "input");
      },
      querySelector() {
        return null;
      },
      getAttribute(name) {
        return name === "data-input-field" ? key : null;
      },
    };
    return el;
  });
  return {
    querySelectorAll(sel) {
      if (sel === "[data-input-field]") return nodes;
      return [];
    },
  };
}

function createParameterizedStory(_mode) {
  story("Pick and quantity", () => {
    scenario("params", ({ given, when, then, expose, input }) => {
      let picked;
      let qty;
      given("ready", () => {});
      when("the Customer selects a Product from the list", () => {
        picked = input("product", "Widget");
      });
      when("the Customer adds with quantity", () => {
        qty = input("quantity", 2);
      });
      then("ok", () => {
        assert.ok(picked);
        assert.ok(qty >= 1);
      });
      expose(() => ({ picked, qty }));
    });
  });
}

describe("scenario input values", () => {
  it("should use Play defaults when Interactive inputs are unset", () => {
    let usedQty;
    function createQtyStory(_mode) {
      story("Add with quantity", () => {
        scenario("qty", ({ given, when, then, expose, input }) => {
          given("ready", () => {});
          when("add", () => {
            usedQty = input("quantity", 2);
          });
          then("ok", () => {});
          expose(() => ({ usedQty }));
        });
      });
    }
    const page = StoryDemoPage.load(createQtyStory, "fake", { mode: "Interactive" });
    page.selectScenario(0);
    page.runner.playNext();
    page.runner.scenario.steps.find((s) => s.kind === "when").fn();
    assert.equal(usedQty, 2);
  });

  it("should let setInputs override quantity used by when", () => {
    let usedQty;
    function createQtyStory(_mode) {
      story("Add with quantity", () => {
        scenario("qty", ({ given, when, then, expose, input }) => {
          given("ready", () => {});
          when("add", () => {
            usedQty = input("quantity", 2);
          });
          then("ok", () => {
            assert.equal(usedQty, input("quantity", 2));
          });
          expose(() => ({ usedQty }));
        });
      });
    }
    const page = StoryDemoPage.load(createQtyStory, "fake", { mode: "Interactive" });
    page.selectScenario(0);
    page.runner.scenario.setInputs({ quantity: 5 });
    page.runner.playNext(); // given
    page.runner.scenario.steps.find((s) => s.kind === "when").fn();
    assert.equal(usedQty, 5);
    assert.equal(page.runner.scenario.expose().usedQty, 5);
  });

  it("should sync data-input-field values from the DOM before when", () => {
    let usedQty;
    function createQtyStory(_mode) {
      story("Add with quantity", () => {
        scenario("qty", ({ given, when, then, expose, input }) => {
          given("ready", () => {});
          when("add", () => {
            usedQty = input("quantity", 2);
          });
          then("ok", () => {});
          expose(() => ({ usedQty }));
        });
      });
    }
    const btn = new StoryDemoControl({
      name: "add",
      storySteps: [{ kind: "when", label: "add", step: "sc-qty001/step-2" }],
    });
    const page = StoryDemoPage.load(createQtyStory, "fake", {
      mode: "Interactive",
      identities: new StepIdentities([{ storyName: "Add with quantity", scenarioIndex: 0, identity: "sc-qty001" }]),
      storyDemoFrame: new StoryDemoFrame([btn]),
    });
    page.selectScenario(0);
    const ok = page.onControlTrigger(btn, fakeRoot([{ key: "quantity", value: 7, type: "number" }]));
    assert.equal(ok, true);
    assert.equal(usedQty, 7);
  });

  it("should set input from data-set-input on the triggered control", () => {
    let picked;
    const row = new StoryDemoControl({
      name: "Gadget",
      controlType: "list",
      storySteps: [{ kind: "when", label: "the Customer selects a Product from the list", step: "sc-prm001/step-2" }],
      element: {
        getAttribute(name) {
          return name === "data-set-input" ? "product" : null;
        },
      },
    });
    const page = StoryDemoPage.load(createParameterizedStory, "fake", {
      mode: "Interactive",
      identities: new StepIdentities([{ storyName: "Pick and quantity", scenarioIndex: 0, identity: "sc-prm001" }]),
      storyDemoFrame: new StoryDemoFrame([row]),
    });
    page.selectScenario(0);
    assert.equal(page.onControlTrigger(row), true);
    picked = page.runner.scenario.expose().picked;
    assert.equal(picked, "Gadget");
  });
});

describe("scenario session values", () => {
  it("should reuse seeded domain instead of factory default", () => {
    const liveCart = { items: [{ product: "Widget" }], id: "live" };
    let used;
    function createSessionStory(_mode) {
      story("Remove", () => {
        scenario("rm", ({ given, when, then, expose, session }) => {
          given("cart", () => {
            used = session("cart", () => ({ items: [{ product: "Gadget" }], id: "factory" }));
          });
          when("go", () => {});
          then("ok", () => {});
          expose(() => ({ cart: used }));
        });
      });
    }
    const page = StoryDemoPage.load(createSessionStory, "fake", { mode: "Interactive" });
    page.selectScenario(0);
    page.runner.scenario.setSeed({ cart: liveCart });
    page.runner.playNext();
    assert.equal(used.id, "live");
    assert.equal(used.items[0].product, "Widget");
  });

  it("should use factory default when session has no seed", () => {
    let used;
    function createSessionStory(_mode) {
      story("Remove", () => {
        scenario("rm", ({ given, when, then, expose, session }) => {
          given("cart", () => {
            used = session("cart", () => ({ items: [{ product: "Gadget" }], id: "factory" }));
          });
          when("go", () => {});
          then("ok", () => {});
          expose(() => ({ cart: used }));
        });
      });
    }
    const page = StoryDemoPage.load(createSessionStory, "fake", { mode: "Interactive" });
    page.selectScenario(0);
    page.runner.playNext();
    assert.equal(used.id, "factory");
  });
});

describe("a story demo control read from the mockup page", () => {
  function element(steps) {
    return {
      getAttribute: (name) => ({ "data-story-steps": steps, "data-name": "Pay" })[name] ?? null,
      textContent: "Pay",
      tagName: "BUTTON",
    };
  }

  describe("whose story steps the UX map wrote", () => {
    it("should hold those steps", () => {
      const control = StoryDemoControl.fromElement(element('[{"kind":"when","label":"the customer pays"}]'));
      assert.deepEqual(control.storySteps, [{ kind: "when", label: "the customer pays" }]);
    });
  });

  describe("whose story steps are not JSON", () => {
    it("should refuse them rather than show the control with no steps", () => {
      assert.throws(() => StoryDemoControl.fromElement(element("[not json")), SyntaxError);
    });
  });
});
