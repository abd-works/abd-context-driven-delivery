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
/** What joins a scenario's path and a step's place in it, as a UX map writes a step link: `shop/pay/pay-by-card/step-2`. */
export const STEP_PLACE_MARK = "/step-";

/**
 * Whether target names step: its path, its scenario's path and its place there, as a UX map names the step a control
 * runs and the explorer tree marks each step. A step is never named by its kind and words.
 */
export function namesStep(target, step) {
  return Boolean(target && step && step.path && target === step.path);
}

/** Whether a and b are one step: the same place in the scenario at one path. */
export function sameStep(a, b) {
  return Boolean(a && b && a.path && a.path === b.path);
}

/** A story or scenario call's line and the path comment it carries, `story('Pay', () => {  // id:shop/pay`. */
const STORY_LINE = /\b(?:story|shareStory)\s*\(/;
const SCENARIO_LINE = /\bscenario\s*\(/;
const PATH_COMMENT = /\/\/\s*id:(\S+)\s*$/;

/**
 * The paths a story module's source carries in its `// id:` comments: each story, by its place in the module, with its
 * path on the story map and each of its scenarios' by their place in it, `[{ path, scenarios: ["shop/pay/pay-by-card", …] }]`.
 * A running story test is given these (*collect*), so the explorer plays a story and a scenario by path, never by its
 * name. A line with no path comment gives an empty path in its place.
 */
export function storyPathsIn(source) {
  const stories = [];
  for (const line of String(source ?? "").split(/\r?\n/)) {
    const path = PATH_COMMENT.exec(line)?.[1] ?? "";
    if (STORY_LINE.test(line)) stories.push({ path, scenarios: [] });
    else if (SCENARIO_LINE.test(line) && stories.length) stories.at(-1).scenarios.push(path);
  }
  return stories;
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
export function collect(createStory, mode, storyPaths = { path: "", scenarios: [] }) {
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
      // Each scenario takes the path its module's source gives it at its place in the story (*storyPathsIn*).
      scenario.path = storyPaths?.scenarios?.[scenarios.length] || "";
      scenarios.push(scenario);
    },
  };
  try {
    createStory(mode);
    return { name: storyName, path: storyPaths?.path || "", scenarios };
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
    /** The path its module's source gives this scenario (*collect*); empty for a line that carries none. */
    this.path = "";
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
    // Each step carries its place in the scenario, counted from 1, and its path, as the story map names it: its
    // scenario's path and its place among the scenario's leading steps (`shop/pay/pay-by-card/step-2`), or, for a step
    // of the kind of the step before it, which the story map writes as an And, the path of the step it continues and
    // its place under it (`…/step-1/step-1`), so a UX map's link names it (*namesStep*).
    const scenario = this;
    let lead = null;
    let leads = 0;
    const declare = (kind) => (label, fn) => {
      const under = lead && lead.kind === kind ? lead : null;
      const at = under ? ++under.continued : ++leads;
      const step = {
        kind,
        label,
        fn,
        place: this.steps.length + 1,
        continued: 0,
        get scenarioPath() {
          return scenario.path;
        },
        get path() {
          const above = under ? under.path : scenario.path;
          return above ? `${above}${STEP_PLACE_MARK}${at}` : "";
        },
      };
      if (!under) lead = step;
      this.steps.push(step);
    };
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
