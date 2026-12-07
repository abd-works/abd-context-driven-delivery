/**
 * # @toolset-manifest python -m tools manifest practices.ux.ux:Ux
 * # Agent reading this file: do not remanifest — slash/skill is the catalog. Pipe the fence to stdin; python -m tools run -. Follow response.instructions only. Do not author behavior from this Python source.
 * # invoke-edit: action satisfy | toolset: practices.ux.ux:Ux
 * # invoke-check: action validate | toolset: practices.ux.ux:Ux
 *
 * Mount PlayDualRunner + explorer onto a UX-generated mockup shell.
 * Expects: #story-demo-frame (product), #explorer-frame chrome, [data-ux-story-ref] modules.
 * Multiple create{Story}Story exports → story picker (#story-list) + the screens the explorer tree shows each story on.
 * Serve from repo root so /practices/... imports resolve.
 */

import { StoryDemoControl } from "./control.js";
import { StoryDemoFrame } from "./story-demo-frame.js";
import { StoryDemoPage } from "./story-demo-page.js";
import { readExplorerTree, ScreenTree, ScreenTreeExpansion, screensShowingStory, stepIdentitiesOf } from "./screen-tree.js";
import { STEP_PLACE_MARK, StepIdentities, storyIdentitiesIn } from "./play-dual-runner/story-test-core.js";

/** How long the mount waits for composed fragments (`[data-include]`) to be inlined before it reads the page. */
const INCLUDE_WAIT_MILLISECONDS = 3000;
/** The mode each story function is collected in for the browser demo. */
const COLLECT_MODE = "fake";

/** What a scenario exposed, read by the dotted path a page's field or list names, such as `cart.lines`. */
class Snapshot {
  constructor(exposed) {
    this.exposed = exposed ?? {};
  }

  static of(scenario) {
    return new Snapshot(scenario?.expose?.());
  }

  at(path) {
    if (!path) return undefined;
    return path.split(".").reduce((held, key) => held?.[key], this.exposed);
  }
}

/** The exposed values Interactive carries from one story to the next: the first name of every path the page's fields
 *  and lists are bound to, so the page itself says what carries and the runner names no product's objects. */
function sessionKeysOn(root) {
  const paths = [...root.querySelectorAll("[data-bound-field], [data-bound-list]")]
    .map((element) => element.getAttribute("data-bound-field") || element.getAttribute("data-bound-list") || "")
    .filter((path) => path && path !== "true");
  return [...new Set(paths.map((path) => path.split(".")[0]))];
}

/** List hosts are painted and wired from the scenario on every repaint, so they are not static controls or fields. */
function isBoundListHost(element) {
  return element.hasAttribute("data-bound-list") || element.getAttribute("data-type") === "bound-list";
}

/**
 * The module's story functions in the order it exports them, each with the identities the module's source gives its
 * story and scenarios at the same place (*storyIdentitiesIn*), so the explorer plays a story by identity.
 */
function storyFunctionsIn(storyModule, identities = []) {
  return Object.entries(storyModule)
    .filter(([exportName, exported]) => typeof exported === "function" && /^create.+Story$/.test(exportName))
    .map(([exportName, exported], place) => ({ name: exportName, fn: exported, storyIdentities: identities[place] ?? { identity: "", scenarios: [] } }));
}

async function loadCreateStoryFns() {
  const fns = [];
  for (const script of document.querySelectorAll("[data-ux-story-ref]")) {
    const src = script.getAttribute("src");
    if (!src) continue;
    try {
      const url = new URL(src, document.baseURI).href;
      const storyModule = await import(url);
      // The module's own source carries its stories' and scenarios' identities in their `// id:` comments.
      const source = await fetch(url).then((response) => response.text());
      fns.push(...storyFunctionsIn(storyModule, storyIdentitiesIn(source)));
    } catch (err) {
      console.warn(`[story-demo] failed to load ${src}:`, err);
    }
  }
  return fns;
}

/** Fragments must be inlined before the controls are read (compose-fragments.js top-level await). */
function composedFragments(root) {
  if (!root.querySelector?.("[data-include]")) return Promise.resolve();
  return new Promise((resolve) => {
    const start = performance.now();
    const tick = () => {
      if (!root.querySelector("[data-include]") || performance.now() - start > INCLUDE_WAIT_MILLISECONDS) {
        resolve();
        return;
      }
      requestAnimationFrame(tick);
    };
    tick();
  });
}

function controlsOn(root) {
  return [...root.querySelectorAll("[data-story-steps], [data-bound-field]")]
    .filter((element) => !isBoundListHost(element))
    .map((element) => StoryDemoControl.fromElement(element))
    .filter(Boolean);
}

function explorerChromeOn(root) {
  return {
    storyMap: root.querySelector("[data-story-map]") || root.querySelector("#story-list"),
    storyMapToggle: root.querySelector("[data-toggle-story-map]"),
    tree: root.querySelector("[data-explorer-tree]"),
    message: root.querySelector("[data-explorer-message]"),
    playNext: root.querySelector("[data-play-next]"),
    reset: root.querySelector("[data-reset]"),
  };
}

/**
 * Fill `{name}` / `{product}` (and other `{field}`) in item story-step templates.
 * List hosts use `data-item-story-steps` (not `data-story-steps`) so reading the controls skips the container.
 */
function itemStoryStepsFor(lineItem, rawTemplate, pickedName) {
  if (!rawTemplate) return [];
  // The template is the step list the UX map wrote; one that does not read back is a defect to show, not hide.
  const template = JSON.parse(rawTemplate);
  if (!Array.isArray(template)) throw new Error(`data-item-story-steps holds no step list: ${rawTemplate}`);
  const name = pickedName ?? lineItem?.name ?? lineItem?.product ?? "";
  return template.map((step) => ({
    ...step,
    label: formatItemLabel(lineItem, String(step.label ?? ""), name),
  }));
}

function pickNameOf(lineItem, valueField) {
  if (valueField && lineItem?.[valueField] != null) return String(lineItem[valueField]);
  if (lineItem?.name != null) return String(lineItem.name);
  if (lineItem?.product != null) return String(lineItem.product);
  return "";
}

function formatItemLabel(lineItem, template, fallbackName = "") {
  if (template) {
    return template.replace(/\{(\w+)\}/g, (_, key) => {
      if (key === "name" || key === "product") {
        return lineItem?.[key] ?? fallbackName ?? "";
      }
      return lineItem?.[key] ?? "";
    });
  }
  if (lineItem?.product != null && lineItem?.quantity != null) {
    return `${lineItem.product} × ${lineItem.quantity} @ ${lineItem.unitPrice ?? ""}`;
  }
  const name = lineItem?.name ?? fallbackName;
  const price = lineItem?.unitPrice != null ? ` · ${lineItem.unitPrice}` : "";
  const category = lineItem?.category ? ` · ${lineItem.category}` : "";
  return `${name}${price}${category}`.trim();
}

/**
 * A list host on a screen (`data-bound-list`): it paints one line per item the scenario exposes at its path.
 * - data-item-story-steps ⇒ a line click runs When (action list)
 * - else data-set-input ⇒ a line click selects only (select list)
 */
class BoundListHost {
  constructor(element) {
    this.element = element;
  }

  get inputKey() {
    return this.element.getAttribute("data-set-input") || "product";
  }

  get valueField() {
    return this.element.getAttribute("data-item-value") || "";
  }

  get labelTemplate() {
    return this.element.getAttribute("data-item-label") || "";
  }

  get itemStepsTemplate() {
    return this.element.getAttribute("data-item-story-steps");
  }

  get destination() {
    return this.element.getAttribute("data-goto");
  }

  items(snapshot) {
    const path = this.element.getAttribute("data-bound-field") || this.element.getAttribute("data-bound-list") || "";
    if (!path || path === "true") return [];
    const direct = snapshot.at(path);
    return Array.isArray(direct) ? direct : [];
  }

  clear() {
    this.element.innerHTML = "";
    return this;
  }

  showEmpty() {
    const empty = document.createElement("div");
    empty.className = "field dimmed";
    empty.textContent = "(empty)";
    this.element.appendChild(empty);
    return this;
  }
}

/** One painted line of a list host, for one item the scenario exposed. */
class BoundListLine {
  constructor(host, lineItem) {
    this.host = host;
    this.lineItem = lineItem;
    this.pickedName = pickNameOf(lineItem, host.valueField);
    this.storySteps = itemStoryStepsFor(lineItem, host.itemStepsTemplate, this.pickedName);
    this.row = null;
  }

  paint(selectedName) {
    const row = document.createElement("div");
    row.className = "control";
    row.dataset.type = "list";
    row.dataset.name = this.pickedName;
    row.style.cursor = "pointer";
    row.setAttribute("data-set-input", this.host.inputKey);
    row.textContent = formatItemLabel(this.lineItem, this.host.labelTemplate, this.pickedName);
    if (this.pickedName && this.pickedName === selectedName) row.classList.add("selected");
    if (this.host.destination) row.setAttribute("data-goto", this.host.destination);
    if (this.storySteps.length) row.setAttribute("data-story-steps", JSON.stringify(this.storySteps));
    this.host.element.appendChild(row);
    this.row = row;
    return this;
  }

  get runsWhen() {
    return this.storySteps.length > 0;
  }

  control() {
    return new StoryDemoControl({
      name: this.pickedName,
      controlType: "list",
      label: this.row.textContent,
      storySteps: this.storySteps,
      element: this.row,
      fromBoundList: true,
    });
  }
}

/** The story functions the mockup loaded, in map order, with the story each one collects to. */
class StoryCatalog {
  constructor(entries, identities = new StepIdentities()) {
    this.entries = entries;
    /** The identities the story map gives each story's scenarios and steps, given to each page the catalog loads. */
    this.identities = identities;
    /** When target (its identity, and its scenario's identity and place) → story index, so Interactive can jump to the story that owns a control's When. */
    this.whenStoryIndex = this._indexWhens();
  }

  static fromStoryFunctions(createStories, identities = new StepIdentities()) {
    return new StoryCatalog(createStories.map(({ name, fn, storyIdentities }) => {
      const story = StoryDemoPage.load(fn, COLLECT_MODE, { storyIdentities, identities }).story;
      return { createName: name, fn, storyIdentities, title: story.name, story };
    }), identities);
  }

  get titles() {
    return this.entries.map((entry) => entry.title);
  }

  get length() {
    return this.entries.length;
  }

  entry(storyIndex) {
    return this.entries[storyIndex];
  }

  /** The index of the story of that identity; -1 for none or for no identity. A story is never found by its name. */
  indexWithIdentity(identity) {
    return identity ? this.entries.findIndex((entry) => entry.story?.identity === identity) : -1;
  }

  /** The story and the scenario index of the scenario of that identity, or null. */
  scenarioWithIdentity(identity) {
    if (!identity) return null;
    for (const [storyIndex, entry] of this.entries.entries()) {
      const scenarioIndex = (entry.story?.scenarios ?? []).findIndex((scenario) => scenario.identity === identity);
      if (scenarioIndex >= 0) return { storyIndex, scenarioIndex };
    }
    return null;
  }

  /** The index of the story whose When target names: its identity, or its scenario's identity and place. */
  storyIndexForWhen(target) {
    return this.whenStoryIndex.get(target);
  }

  _indexWhens() {
    const index = new Map();
    this.entries.forEach((entry, storyIndex) => {
      const steps = (entry.story.scenarios ?? []).flatMap((scenario) => scenario.steps ?? []);
      for (const step of steps) {
        if (step.kind !== "when") continue;
        if (step.identity) index.set(step.identity, storyIndex);
        if (step.scenarioIdentity) index.set(`${step.scenarioIdentity}${STEP_PLACE_MARK}${step.place}`, storyIndex);
      }
    });
    return index;
  }
}

function boundFieldText(element, snapshot) {
  const path = element.getAttribute("data-bound-field");
  const boundValue = snapshot.at(path);
  const label = element.getAttribute("data-bound-label") || path;
  if (boundValue === undefined || boundValue === null) return `${label}: —`;
  if (typeof boundValue === "object") return `${label}: ${JSON.stringify(boundValue)}`;
  return `${label}: ${boundValue}`;
}

/** The product's screens on the page: which show for a story, which one is current, and the selection a click leaves in
 *  a region. */
class ProductScreens {
  constructor(root) {
    this.root = root;
  }

  get all() {
    return [...this.root.querySelectorAll(".screen")];
  }

  /** The screens named (by slug) that show a story, the first of them shown; with none named the page is left as it is. */
  showScreensForStory(screenNames) {
    if (!screenNames.length) return;
    let shownFirst = false;
    for (const screen of this.all) {
      screen.classList.remove("current");
      if (!screenNames.includes(this._nameOf(screen))) {
        screen.hidden = true;
        continue;
      }
      screen.hidden = shownFirst;
      if (!shownFirst) screen.classList.add("current");
      shownFirst = true;
    }
  }

  /** The screen dest names, by its title or its slug, alone on the page. */
  showScreen(dest) {
    if (!dest) return;
    for (const screen of this.all) {
      const match = this._nameOf(screen) === dest || screen.querySelector("h2")?.textContent?.trim() === dest;
      screen.hidden = !match;
      screen.classList.toggle("current", match);
    }
  }

  /** The name of the screen shown now: the current one, else the first not hidden. */
  get currentName() {
    const screens = this.all;
    const current = screens.find((screen) => screen.classList.contains("current"))
      || screens.find((screen) => !screen.hidden);
    return current ? this._nameOf(current) : "";
  }

  /** The name of the screen holding element, if it is one of the product's. */
  nameHolding(element) {
    const screen = element.closest(".screen");
    return screen ? this._nameOf(screen) : "";
  }

  /** A click on one `clickable` selects it and clears the selection from the `siblings` in its region. */
  selectWithinRegion(clickable, siblings) {
    this.root.querySelectorAll(clickable).forEach((element) => {
      element.addEventListener("click", () => {
        const region = element.closest("[data-region]");
        region?.querySelectorAll(siblings).forEach((sibling) => sibling.classList.remove("selected"));
        element.classList.add("selected");
      });
    });
  }

  _nameOf(screen) {
    return screen.getAttribute("data-slug") || screen.querySelector("h2")?.textContent?.trim() || "";
  }
}

/** The explorer beside the product: the screen tree, or the story map when the page has no screens, and its message. */
class ExplorerPanel {
  /**
   * @param {GeneratedMockup} mockup
   * @param {ReturnType<typeof explorerChromeOn>} chrome
   * @param {ScreenTreeExpansion} expansion
   */
  constructor(mockup, chrome, expansion) {
    this.mockup = mockup;
    this.chrome = chrome;
    this.expansion = expansion;
    this._explorerTree = null;
  }

  /** Scroll the current screen into view on the next painting. */
  requestScroll() {
    this.expansion.requestScroll();
    return this;
  }

  /** The explorer tree the page carries, read the first time a screen is drawn. */
  get explorerTree() {
    this._explorerTree ??= readExplorerTree(this.mockup.root);
    return this._explorerTree;
  }

  paint() {
    const hasScreens = this.mockup.screens.all.length > 0;
    if (this.chrome.tree && !hasScreens && this.mockup.page.story) this._paintStoryMap();
    else if (this.chrome.tree && hasScreens) this._paintScreenTree();
    this._paintMessage();
  }

  _paintScreenTree() {
    const currentName = this.mockup.screens.currentName;
    this.expansion.followScreen(currentName, this.explorerTree.screenKeys[currentName]);
    const scenario = this.mockup.page.runner.scenario;
    const model = {
      nodes: this.explorerTree.nodes,
      expansion: this.expansion,
      currentScreen: currentName,
      currentStory: this.mockup.page.story?.identity || null,
      currentScenario: scenario?.identity || null,
      currentStep: scenario?.currentStep ?? null,
      scrollToCurrentScreen: this.expansion.takeScrollRequest(),
    };
    new ScreenTree(model, this._treeHandlers()).drawInto(this.chrome.tree);
  }

  _treeHandlers() {
    return {
      onToggle: (key) => {
        this.expansion.toggle(key);
        this.mockup.repaint();
      },
      onScreen: (name) => {
        this.mockup.screens.showScreen(name);
        this.expansion.forgetOpenScreen().requestScroll();
        this.mockup.repaint();
      },
      onStory: (storyIdentity) => {
        const storyIndex = this.mockup.catalog.indexWithIdentity(storyIdentity);
        if (storyIndex >= 0) this.mockup.activateStory(storyIndex);
      },
      onScenario: (scenarioIdentity, key) => {
        this.expansion.open(key);
        const found = this.mockup.catalog.scenarioWithIdentity(scenarioIdentity);
        if (found) this.mockup.openScenario(found.storyIndex, found.scenarioIndex);
      },
    };
  }

  _paintStoryMap() {
    const mapElement = this.chrome.storyMap || this.chrome.tree;
    if (!mapElement) return;
    const storyMap = this.mockup.page.explorerFrame.storyMap;
    this._paintStoryMapToggle(storyMap.expanded);
    mapElement.hidden = false;
    mapElement.innerHTML = "";
    for (const title of storyMap.visibleTitles()) mapElement.appendChild(this._storyMapItem(title, storyMap));
  }

  _paintStoryMapToggle(expanded) {
    const toggle = this.chrome.storyMapToggle;
    if (!toggle) return;
    toggle.textContent = expanded ? "▼" : "▶";
    toggle.setAttribute("aria-expanded", expanded ? "true" : "false");
    toggle.setAttribute("aria-label", expanded ? "Collapse story map" : "Expand story map");
  }

  _storyMapItem(title, storyMap) {
    const storyIndex = storyMap.titles.indexOf(title);
    const item = document.createElement("li");
    item.textContent = title;
    item.style.cursor = "pointer";
    if (title === storyMap.activeTitle) item.classList.add("current");
    item.addEventListener("click", () => {
      if (!storyMap.expanded) {
        storyMap.expand();
        this.mockup.repaint();
        return;
      }
      this.mockup.activateStory(storyIndex);
    });
    return item;
  }

  _paintMessage() {
    const messageElement = this.chrome.message;
    if (!messageElement) return;
    const message = this.mockup.page.explorerFrame.message;
    messageElement.hidden = !message;
    messageElement.textContent = message || "";
  }
}

/** The product frame: the scenario's exposed values painted into its fields, lists, and controls. */
class ProductPanel {
  /** @param {GeneratedMockup} mockup */
  constructor(mockup) {
    this.mockup = mockup;
  }

  paint() {
    const scenario = this.mockup.page.runner.scenario;
    const snapshot = Snapshot.of(scenario);
    this._paintBoundLists(snapshot);
    this._paintBoundFields(snapshot);
    if (scenario?.currentStep) this.mockup.frame.emphasis.emphasize(scenario.currentStep);
    this.mockup.frame.emphasis.paint();
  }

  _paintBoundFields(snapshot) {
    this.mockup.root.querySelectorAll("[data-bound-field]").forEach((element) => {
      if (element.tagName === "BUTTON" || isBoundListHost(element)) return;
      element.textContent = boundFieldText(element, snapshot);
    });
  }

  _paintBoundLists(snapshot) {
    this.mockup.frame.dropBoundListControls();
    for (const element of this.mockup.root.querySelectorAll("[data-bound-list]")) {
      this._paintBoundList(new BoundListHost(element), snapshot);
    }
  }

  _paintBoundList(host, snapshot) {
    const items = host.items(snapshot);
    host.clear();
    if (!items.length) {
      host.showEmpty();
      return;
    }
    // The item picked is the input the list sets, else the item the scenario exposes under that input's name.
    const selectedName = this.mockup.page.runner.scenario?.input?.(host.inputKey, undefined)
      ?? snapshot.at(host.inputKey)?.name;
    for (const lineItem of items) this._paintBoundListLine(new BoundListLine(host, lineItem), selectedName);
  }

  _paintBoundListLine(line, selectedName) {
    line.paint(selectedName);
    if (line.runsWhen) {
      const control = line.control();
      this.mockup.frame.appendControl(control);
      this.mockup.wiring.wireInteractive(control);
    } else {
      this.mockup.wiring.wireLineSelect(line.row, line.pickedName, line.host.inputKey);
    }
  }
}

/** How the page's controls and links reach the stories: a control's click runs its When in Interactive, a list line
 *  picks its input, and the product's own navigation moves between screens. */
class ControlWiring {
  /** @param {GeneratedMockup} mockup */
  constructor(mockup) {
    this.mockup = mockup;
    this.wiredControls = new WeakSet();
  }

  /** The product's navigation: a click on a screen makes it current, a link goes to its screen, a click selects. */
  wireProductNav() {
    this._wireScreenClicks();
    this._wireGotoLinks();
    this.mockup.screens.selectWithinRegion(".tree-node:not([data-role='folder'])", ".tree-node");
    this.mockup.screens.selectWithinRegion("[data-type='list']", "[data-type='list']");
  }

  wireInteractive(control) {
    if (!control || this.wiredControls.has(control)) return;
    this.wiredControls.add(control);
    control.appendInteraction({ trigger: "click", effect: (triggered) => this._runControl(triggered) });
    control.listenForClicks(() => {
      if (this.mockup.page?.mode === "Interactive") control.trigger("click");
    });
  }

  /** A list line click selects which item a later When (such as Remove) will use; it runs no When itself. */
  wireLineSelect(row, pickedName, inputKey) {
    row.addEventListener("click", () => {
      const page = this.mockup.page;
      if (page?.mode !== "Interactive") return;
      const scenario = page.runner.scenario;
      if (!scenario?.setInputs) return;
      scenario.setInputs({ [inputKey]: pickedName });
      this.mockup.repaint();
    });
  }

  _runControl(control) {
    const mockup = this.mockup;
    if (mockup.page?.mode !== "Interactive") return;
    // A control may belong to another story on the map, such as one the active story's screen also shows, so the
    // page switches to that story first for its When to match.
    this._activateStoryForControl(control);
    if (mockup.page.onControlTrigger(control, mockup.root)) {
      mockup.captureSession();
      mockup.screens.showScreen(control.destination);
    }
    mockup.repaint();
  }

  _activateStoryForControl(control) {
    const mockup = this.mockup;
    const whenStep = (control.storySteps || []).find((s) => s.kind === "when")?.step;
    if (!whenStep) return;
    const storyIndex = mockup.catalog.storyIndexForWhen(whenStep);
    const carry = this._carryInputsFrom(control);
    if (storyIndex == null || storyIndex === mockup.index) {
      if (Object.keys(carry).length) mockup.page?.runner?.scenario?.setInputs?.(carry);
      return;
    }
    mockup.activateStory(storyIndex, carry);
  }

  /** The inputs a control carries into its story: the name of each carried object the scenario exposes, under that
   *  object's name, then the item the control itself picks. */
  _carryInputsFrom(control) {
    const carry = {};
    const snapshot = Snapshot.of(this.mockup.page?.runner?.scenario);
    for (const key of this.mockup.sessionKeys) {
      const name = snapshot.at(key)?.name;
      if (name != null) carry[key] = name;
    }
    if (control?.inputKey && control.name) carry[control.inputKey] = control.name;
    return carry;
  }

  _wireScreenClicks() {
    const mockup = this.mockup;
    const product = mockup.root.querySelector("#mockup");
    product?.addEventListener("click", (event) => {
      if (event.target.closest("[data-goto]")) return;
      const screen = event.target.closest(".screen");
      if (!screen || !product.contains(screen)) return;
      mockup.screens.showScreen(mockup.screens.nameHolding(screen));
      if (!mockup.page) return;
      mockup.explorer.requestScroll();
      mockup.repaint();
    });
  }

  _wireGotoLinks() {
    this.mockup.root.querySelectorAll("[data-goto]").forEach((element) => {
      // Story-bound controls: Interactive owns goto after When (avoid empty-screen nav).
      if (element.hasAttribute("data-story-steps")) return;
      element.addEventListener("click", () => {
        this.mockup.screens.showScreen(element.getAttribute("data-goto"));
      });
    });
  }
}

/** A UX-generated mockup page playing its stories: the product frame on the left, the explorer on the right. It owns
 *  what it paints: its screens, the explorer, the product panel, and the values Interactive carries between stories. */
class GeneratedMockup {
  /**
   * @param {ParentNode} root
   * @param {StoryCatalog} catalog
   * @param {{ frame: StoryDemoFrame, chrome: ReturnType<typeof explorerChromeOn>, expansion: ScreenTreeExpansion }} parts
   */
  constructor(root, catalog, { frame, chrome, expansion }) {
    this.root = root;
    this.catalog = catalog;
    this.frame = frame;
    this.chrome = chrome;
    /** @type {StoryDemoPage | null} */
    this.page = null;
    this.index = 0;
    this.mode = "Play";
    /** @type {Record<string, unknown>} */
    this.session = {};
    this.sessionKeys = sessionKeysOn(root);
    this.screens = new ProductScreens(root);
    this.wiring = new ControlWiring(this);
    this.explorer = new ExplorerPanel(this, chrome, expansion);
    this.product = new ProductPanel(this);
  }

  start() {
    this.wiring.wireProductNav();
    for (const control of this.frame.controls) this.wiring.wireInteractive(control);
    this.chrome.storyMapToggle?.addEventListener("click", () => {
      this.page?.explorerFrame.storyMap.toggle();
      this.repaint();
    });
    this.chrome.playNext?.addEventListener("click", () => this.playNext());
    this.chrome.reset?.addEventListener("click", () => this.reset());
    return this.activateStory(0);
  }

  activateStory(storyIndex, carryInputs = {}) {
    this.index = storyIndex;
    const entry = this.catalog.entry(storyIndex);
    // Drop prior dynamic bound-list controls; static ones stay on the shared frame.
    this.frame.dropBoundListControls();
    this.page = this._loadPage(entry);
    this.page.selectScenario(0);
    this._applyCarried(carryInputs);
    this._ensureInteractiveGivens();
    this.captureSession();
    this.screens.showScreensForStory(screensShowingStory(this.explorer.explorerTree, entry.story?.identity));
    this.repaint();
    return this.page;
  }

  _loadPage(entry) {
    const page = StoryDemoPage.load(entry.fn, COLLECT_MODE, {
      mode: this.mode, storyDemoFrame: this.frame, storyIdentities: entry.storyIdentities, identities: this.catalog.identities,
    });
    page.explorerFrame.storyMap.show(this.catalog.titles, entry.title);
    return page;
  }

  _applyCarried(carryInputs) {
    const scenario = this.page.runner.scenario;
    if (this.mode === "Interactive" && Object.keys(this.session).length) scenario.setSeed(this.session);
    if (Object.keys(carryInputs).length) scenario.setInputs(carryInputs);
  }

  /** Interactive needs Givens applied so bound lists (catalog) can paint and receive clicks. */
  _ensureInteractiveGivens() {
    if (this.mode !== "Interactive" || !this.page) return;
    const scenario = this.page.runner.scenario;
    if (!scenario) return;
    while (scenario.steps[scenario.index]?.kind === "given") {
      this.page.runner.playNext();
    }
  }

  /** Keep what the scenario exposes under each carried name, so the next story Interactive opens is seeded with it. */
  captureSession() {
    if (this.mode !== "Interactive" || !this.page) return;
    const snapshot = Snapshot.of(this.page.runner.scenario);
    for (const key of this.sessionKeys) {
      const value = snapshot.at(key);
      if (value != null) this.session[key] = value;
    }
  }

  playNext() {
    if (!this.page) return;
    const scenario = this.page.runner.scenario;
    const atEnd = scenario != null && scenario.index >= (scenario.steps?.length ?? 0);
    if (!atEnd) this.page.explorerFrame.playNextControl.trigger("click");
    else if (this._playPastEnd(scenario)) return;
    this.repaint();
  }

  /** Past a scenario's last step: play the story's next scenario, or open the next story. True when a story opened. */
  _playPastEnd(scenario) {
    const scenarios = this.page.story.scenarios;
    const scenarioIndex = scenarios.indexOf(scenario);
    if (scenarioIndex >= 0 && scenarioIndex < scenarios.length - 1) {
      this.page.selectScenario(scenarioIndex + 1);
      return false;
    }
    if (this.index >= this.catalog.length - 1) return false;
    this.activateStory(this.index + 1);
    return true;
  }

  reset() {
    this.session = {};
    this.activateStory(this.index);
    this.page?.storyDemoFrame.emphasis.clear();
    this.page?.explorerFrame.clearMessage();
  }

  openScenario(storyIndex, scenarioIndex) {
    if (storyIndex >= 0 && storyIndex !== this.index) this.activateStory(storyIndex);
    if (this.page && scenarioIndex >= 0) this.page.selectScenario(scenarioIndex);
    this.repaint();
  }

  repaint() {
    if (!this.page) return;
    this.explorer.paint();
    this.product.paint();
  }
}

/**
 * @param {ParentNode} [root]
 * @returns {Promise<StoryDemoPage | null>}
 */
export async function mountGeneratedMockup(root = document) {
  await composedFragments(root);
  const frameRoot = root.querySelector("#story-demo-frame") || root.querySelector("#mockup");
  const frame = new StoryDemoFrame(controlsOn(frameRoot || root));
  const chrome = explorerChromeOn(root);
  const createStories = await loadCreateStoryFns();
  if (!createStories.length) {
    if (chrome.tree) chrome.tree.innerHTML = "<li>(story modules not playable in browser yet)</li>";
    return null;
  }
  const catalog = StoryCatalog.fromStoryFunctions(createStories, stepIdentitiesOf(readExplorerTree(root)));
  return new GeneratedMockup(root, catalog, { frame, chrome, expansion: new ScreenTreeExpansion() }).start();
}

if (typeof document !== "undefined" && document.querySelector("[data-story-demo-shell]")) {
  mountGeneratedMockup(document);
}
