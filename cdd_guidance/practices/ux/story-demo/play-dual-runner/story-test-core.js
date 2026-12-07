/**
 * # @toolset-manifest python -m tools manifest practices.clean_engineering.clean_engineering:CleanEngineering
 * # Agent reading this file: do not remanifest — slash/skill is the catalog. Pipe the fence to stdin; python -m tools run -. Follow response.instructions only. Do not author behavior from this Python source.
 * # invoke-edit: action satisfy | toolset: practices.clean_engineering.clean_engineering:CleanEngineering
 * # invoke-check: action validate | toolset: practices.clean_engineering.clean_engineering:CleanEngineering
 *
 * Browser-safe Given/When/Then — no node:test import.
 * PlayDualRunner#collect uses the collector path.
 * Node tests: import story-test-node first (registers testBackend).
 */

let activeCollector = null;
/** What joins a scenario's identity and a step's place in it, as a UX map writes a step link: `sc-4r82ex/step-2`. */
export const STEP_PLACE_MARK = "/step-";

/**
 * Whether target names step: the step's own identity, or its scenario's identity and its place there, as a UX map
 * names the step a control runs and the explorer tree marks each step. A step is never named by its kind and words.
 */
export function namesStep(target, step) {
  if (!target || !step) return false;
  if (step.identity && target === step.identity) return true;
  return Boolean(step.scenarioIdentity && step.place && target === `${step.scenarioIdentity}${STEP_PLACE_MARK}${step.place}`);
}

/** Whether a and b are one step: the same own identity, or the same place in the same scenario. */
export function sameStep(a, b) {
  if (!a || !b) return false;
  if (a.identity && a.identity === b.identity) return true;
  return Boolean(a.scenarioIdentity && a.place && a.scenarioIdentity === b.scenarioIdentity && a.place === b.place);
}

/**
 * The identities the story map gives a story's scenarios and steps, which a running story test does not carry: each
 * scenario's by its index in its story, and a step's own by its place in its scenario. Each record is
 * `{ storyName, scenarioIndex, identity, steps: [{ place, identity }] }`, as the explorer tree lists them.
 */
export class StepIdentities {
  constructor(records = []) {
    this._records = records;
  }

  /** Give each scenario of the collected story, and each of its steps, the identity the story map gives it. */
  identify(collectedStory) {
    (collectedStory?.scenarios ?? []).forEach((collected, scenarioIndex) => {
      const record = this._records.find((r) => r.storyName === collectedStory.name && r.scenarioIndex === scenarioIndex);
      if (!record) return;
      collected.identity = record.identity || "";
      for (const step of collected.steps ?? []) {
        step.identity = (record.steps ?? []).find((s) => s.place === step.place)?.identity || "";
      }
    });
    return collectedStory;
  }
}
/** @type {{ story(name: string, build: Function): void, scenario(name: string, build: Function): void } | null } */
let testBackend = null;

export function isCollecting() {
  return activeCollector != null;
}

/** Register node:test (or other) backend. Call from story-test-node on load. */
export function setTestBackend(backend) {
  testBackend = backend;
}

/**
 * @param {(mode: string) => void} createStory
 * @param {string} mode
 * @returns {{ name: string, scenarios: object[] }}
 */
export function collect(createStory, mode) {
  const scenarios = [];
  let storyName = "";
  activeCollector = {
    beginStory(name) {
      storyName = name;
    },
    get storyName() {
      return storyName;
    },
    addScenario(scenario) {
      scenarios.push(scenario);
    },
  };
  try {
    createStory(mode);
    return { name: storyName, scenarios };
  } finally {
    activeCollector = null;
  }
}

export function story(name, build) {
  if (activeCollector) {
    activeCollector.beginStory(name);
    build();
    return;
  }
  if (testBackend) {
    return testBackend.story(name, build);
  }
  throw new Error(
    "story() requires PlayDualRunner#collect (browser) or import story-test-node first (node tests)",
  );
}

/**
 * A scenario the runner collected: its Given/When/Then steps, which step plays next, and the inputs and
 * seeded domain values Interactive gives it.
 */
class CollectedScenario {
  constructor(name, build, storyName = "") {
    this.name = name;
    this.storyName = storyName;
    /** The identity the story map gives this scenario (*StepIdentities*); empty until it is identified. */
    this.identity = "";
    this.steps = [];
    this.index = 0;
    /** @type {Record<string, unknown>} Interactive / Play overrides (e.g. quantity). */
    this.inputs = {};
    /** @type {Record<string, unknown>} Interactive domain carried across stories (cart, …). */
    this.seed = {};
    this._exposeGetter = () => ({});
    this.input = this.input.bind(this);
    this.session = this.session.bind(this);
    build(this._steps());
  }

  /** What the story function's `scenario(name, build)` callback receives to declare its steps. */
  _steps() {
    // Each step carries its place in the scenario, counted from 1, and its scenario's identity, so a UX map's link
    // (`sc-…/step-2`) or the step's own identity once the story map gives it (*StepIdentities*) names it (*namesStep*).
    const scenario = this;
    const declare = (kind) => (label, fn) => this.steps.push({
      kind,
      label,
      fn,
      place: this.steps.length + 1,
      identity: "",
      get scenarioIdentity() {
        return scenario.identity;
      },
    });
    return {
      given: declare("given"),
      when: declare("when"),
      then: declare("then"),
      expose: (getter) => {
        this._exposeGetter = getter;
      },
      input: this.input,
      session: this.session,
    };
  }

  input(key, defaultValue) {
    if (key in this.inputs && this.inputs[key] !== undefined && this.inputs[key] !== "") {
      return this.inputs[key];
    }
    return defaultValue;
  }

  /** Prefer live Interactive domain; otherwise factory default (Play / first visit). */
  session(key, defaultValue) {
    if (key in this.seed && this.seed[key] != null) return this.seed[key];
    return typeof defaultValue === "function" ? defaultValue() : defaultValue;
  }

  setInputs(values = {}) {
    Object.assign(this.inputs, values);
  }

  setSeed(values = {}) {
    Object.assign(this.seed, values);
  }

  expose() {
    return this._exposeGetter();
  }

  /** The first of this scenario's steps that storySteps names (each one's `step`, *namesStep*), of kind when given. */
  stepMatching(storySteps, { kind } = {}) {
    const wanted = (storySteps || []).filter((s) => !kind || s.kind === kind);
    for (const wantedStep of wanted) {
      const hit = this.steps.find((s) => namesStep(wantedStep.step, s));
      if (hit) return hit;
    }
    return null;
  }

  get currentStep() {
    if (this.index === 0) return this.steps[0] ?? null;
    return this.steps[this.index - 1] ?? null;
  }
}

export function scenario(name, build) {
  if (activeCollector) {
    activeCollector.addScenario(new CollectedScenario(name, build, activeCollector.storyName));
    return;
  }
  if (testBackend) {
    return testBackend.scenario(name, build);
  }
  throw new Error(
    "scenario() requires PlayDualRunner#collect (browser) or import story-test-node first (node tests)",
  );
}
