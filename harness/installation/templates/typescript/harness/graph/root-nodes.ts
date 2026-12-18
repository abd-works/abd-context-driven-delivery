// The nodes of a root a page shows whole, such as the Story UI's story map, as its practice's generated kinds say they
// are held, the same for every practice: each node holds the nodes under it in the lists its kind names (NodeKind
// childLists, an epic's epics and stories), and names nodes held elsewhere in its reference lists (an increment's
// stories). Each edit drawn at once on the root's data is made here (ShownOn, given to RootShownWhole's sending): a node
// changed, renamed, described, removed, moved beside another or under another, added, or named where the graph names it
// now, each found by its path, so no page keeps a list of where a kind of node is held, nor guesses one. Written by the
// CDD installer into the language adapters from harness/installation/templates/typescript/harness/graph/root-nodes.ts:
// change the template, not this.
import type { NodeKind } from '../../cdd-node-kinds';
import { DRAWS_NOTHING } from './drawn-edits';
import type { NodeEntry } from './node-view';
import { kindOfType, type NodeHeldNow, type ShownOn } from './root-shown-whole';

// A node of a root as the page holds it: its path, its type as Python sends it, the id the graph holds it at, and the
// lists of the nodes under it.
export type HeldNode = { read_path: string; type?: string; node_id?: string; [list: string]: unknown };

// A node an add puts on the root: its type says which list of its parent holds it.
export type NodeAdded = HeldNode & { type: string };

// A node being added, before Python has read it: what its add says of it alone, its name and what a person reads its type
// as, beside its type and path.
export type NodeBeingAdded = NodeAdded & { name: string; type_label: string };

// A field of a node as a page names it, such as descriptionText, as the node's data holds it, description_text.
const heldAs = (field: string): string => field.replace(/[A-Z]/g, capital => `_${capital.toLowerCase()}`);

export class RootNodes<Data extends object> {
  // Whether a node of a type can hold a node of some types, by both, as the kinds answered it once.
  readonly #holding = new Map<string, boolean>();

  constructor(private readonly kinds: NodeKind[]) {}

  // The lists a node of type holds the nodes under it in, as its kind names them; none for a type no kind takes.
  listsOf(type: string | undefined): string[] {
    return Object.keys(this.kindOf(type)?.childLists ?? {});
  }

  // The list a node of parentType holds a node of type in: the one its kind names as holding that type, or a type of the
  // kind type names, as a step being added, typed Step, is held where a Given, When or Then is; none when its kind holds
  // no such node.
  listOf(parentType: string | undefined, type: string): string | undefined {
    const lists = this.kindOf(parentType)?.childLists ?? {};
    const types = [type, ...(this.kindOf(type)?.nodeTypes ?? [])];
    return Object.keys(lists).find(list => lists[list]!.some(held => types.includes(held)));
  }

  // The root with change made on every list of nodes it holds at any depth, each list made anew, its nodes changed first.
  eachList(root: Data, change: (list: HeldNode[], key: string) => HeldNode[]): Data {
    return this.walked(root as unknown as HeldNode, change) as unknown as Data;
  }

  // The node at path, at any depth; none when the root holds none.
  found(root: Data, path: string): HeldNode | undefined {
    let held: HeldNode | undefined;
    this.eachList(root, list => {
      held = held ?? list.find(each => each.read_path === path);
      return list;
    });
    return held;
  }

  // The node at path changed by change, wherever it is.
  changed(path: string, change: (node: HeldNode) => HeldNode): ShownOn<Data> {
    return (root, saved) => this.eachList(root, list => list.map(each => (each.read_path === saved(path) ? change(each) : each)));
  }

  // A node of type being added, before Python has read it: its name, its type and the path the page shows it at, the
  // file and practice its tools name it by, no description, as a node is added by its name alone, and an empty list for
  // each list its kind holds nodes under it in or names them in; nothing Python has not said, such as the question its
  // Delete asks, which Delete asks by its kind until Python's read of the node made says it (removalAsked).
  adding(type: string, node: { read_path: string; name: string; file: string; practice: string }): NodeBeingAdded {
    const kind = this.kindOf(type);
    const lists = Object.fromEntries([...Object.keys(kind?.childLists ?? {}), ...(kind?.referenceLists ?? [])].map(list => [list, []]));
    const { read_path, name, file, practice } = node;
    return { ...lists, node_id: read_path, name, type, type_label: type, path: read_path, read_path, file, file_named_by_tools: file, practice, source: null, description_text: '' };
  }

  // The node the graph holds as node says drawn with the question Delete asks of it now, at its path now.
  heldNow(node: NodeHeldNow): ShownOn<Data> {
    return this.changed(node.path, held => ({ ...held, removal_question: node.removal_question }));
  }

  renamed(path: string, name: string): ShownOn<Data> {
    return this.changed(path, node => ({ ...node, name }));
  }

  described(path: string, description: string): ShownOn<Data> {
    return this.changed(path, node => ({ ...node, description_text: description }));
  }

  // The node at path taken off the root with every node under it, and out of each list naming it elsewhere.
  removed(path: string): ShownOn<Data> {
    return (root, saved) => {
      const gone = saved(path);
      const taken = this.eachList(root, list => list.filter(each => each.read_path !== gone));
      return this.referencesChanged(taken, names => names.filter(each => each.read_path !== gone));
    };
  }

  // The node at path taken from where it is and put just before, or just after, the node carrying other, in other's list.
  movedBeside(path: string, other: string, side: 'before' | 'after'): ShownOn<Data> {
    return this.moved(path, (list, node) => {
      const at = list.findIndex(each => each.read_path === other);
      if (at < 0) return list;
      const to = side === 'before' ? at : at + 1;
      return [...list.slice(0, to), node, ...list.slice(to)];
    });
  }

  // The node at path taken from where it is and put last under the node carrying parent, in the list the parent's kind
  // holds its type in, else in the list of the name it is held in now.
  movedUnder(path: string, parent: string): ShownOn<Data> {
    return (root, saved) => {
      const node = this.found(root, saved(path));
      const under = this.found(root, saved(parent));
      if (!node || !under) return root;
      const key = this.listOf(under.type, String(node.type)) ?? this.heldIn(root, node.read_path);
      if (!key) return root;
      const taken = this.eachList(root, list => list.filter(each => each.read_path !== node.read_path));
      return this.changed(parent, held => ({ ...held, [key]: [...((held[key] as HeldNode[] | undefined) ?? []), node] }))(taken, saved);
    };
  }

  // node put under the node carrying parent, the root's top for null, in the list the parent's kind holds its type in,
  // before the node carrying before, else last; once only, so a root that holds a node at its path already, as a read
  // after its add answered does, is drawn as it is. A parent whose kind holds no node of its type draws nothing.
  added(node: NodeAdded, parent: string | null, before?: string): ShownOn<Data> {
    const placed = (list: HeldNode[]) => {
      const at = before === undefined ? -1 : list.findIndex(each => each.read_path === before);
      return at < 0 ? [...list, node] : [...list.slice(0, at), node, ...list.slice(at)];
    };
    return (root, saved) => {
      if (this.found(root, node.read_path)) return root;
      if (parent === null) {
        const key = this.listOf((root as unknown as HeldNode).type, node.type);
        return key ? ({ ...root, [key]: placed(((root as unknown as HeldNode)[key] as HeldNode[] | undefined) ?? []) } as Data) : root;
      }
      const under = this.found(root, saved(parent));
      const key = under && this.listOf(under.type, node.type);
      if (!key) return root;
      return this.changed(parent, held => ({ ...held, [key]: placed((held[key] as HeldNode[] | undefined) ?? []) }))(root, saved);
    };
  }

  // Every node of the root, and every list naming one elsewhere, named at the path the graph names it by now (saved, the
  // page's record of places), as a rename or a move to another parent leaves a node and every node under it; a node no
  // edit moved keeps its path.
  get namedNow(): ShownOn<Data> {
    return (root, saved) => {
      const named = this.eachList(root, list => list.map(each => (saved(each.read_path) === each.read_path ? each : { ...each, read_path: saved(each.read_path), path: saved(each.read_path) })));
      return this.referencesChanged(named, names => names.map(each => ({ ...each, read_path: saved(each.read_path) })));
    };
  }

  // The one drawing of what the person entered in a node's view (NodeEntry), on the node at path: a field typed sets the
  // node's field of that name; a rename, a description and a removal draw as those edits do anywhere on the page; a
  // field edited sets that cell of a node's row when it has one, else its field. An entry no drawing knows draws
  // nothing, and the root the edit answers shows it.
  enteredOn(path: string, entry: NodeEntry): ShownOn<Data> {
    if ('field' in entry) return this.fieldEntered(path, entry.field, String(entry.value));
    if (entry.operation === 'remove') return this.removed(path);
    if (entry.operation === 'rename') return this.renamed(path, String(entry.values.name));
    if (entry.operation === 'editField') return this.cellEntered(path, String(entry.values.field), String(entry.values.text));
    return DRAWS_NOTHING;
  }

  // The paths of every node node holds at any depth.
  within(node: HeldNode): ReadonlySet<string> {
    const paths = new Set<string>();
    this.walked(node, list => {
      for (const each of list) paths.add(each.read_path);
      return list;
    });
    return paths;
  }

  // Every node of types that node holds at any depth, each before the nodes it holds, a node's lists taken in the order
  // its kind names them: the one walk of a root's lists, so a practice's sub-type keeps none of its own, as the story
  // map's epics within an epic or the stories an epic shows. It walks only through a node whose kind can hold a node of
  // those types at some depth, so a story map's walk for its epics and stories never walks a story's scenarios or steps.
  nodesWithin(node: HeldNode, types: readonly string[]): HeldNode[] {
    const found: HeldNode[] = [];
    const walk = (held: HeldNode) => {
      for (const key of this.listsOf(held.type)) {
        const list = held[key];
        if (!Array.isArray(list)) continue;
        for (const each of list as HeldNode[]) {
          if (each.type !== undefined && types.includes(each.type)) found.push(each);
          if (this.canHold(each.type, types)) walk(each);
        }
      }
    };
    walk(node);
    return found;
  }

  // The paths of the nodes the root holds at any depth whose ids are among ids: how a page
  // that draws its nodes by path finds the nodes the session keeps by id (PageOpenNodes); an id no node holds is left out.
  pathsOf(root: Data, ids: Iterable<string>): string[] {
    const wanted = new Set(ids);
    return this.held(root).flatMap(node => (node.node_id && wanted.has(node.node_id) ? [node.read_path] : []));
  }

  // The ids of the nodes the root holds at any depth at paths: how a page that draws its
  // nodes by path tells the session which it shows open; a path no node with an id holds, as a node being added, is left out.
  idsOf(root: Data, paths: Iterable<string>): string[] {
    const wanted = new Set(paths);
    return this.held(root).flatMap(node => (node.node_id && wanted.has(node.read_path) ? [node.node_id] : []));
  }

  // Whether node can be moved under parent: parent is neither node nor any node under it. Whether the move is allowed
  // is Python's to decide (its move_under refuses it); this only keeps a page from offering a drop into itself.
  canMoveUnder(node: HeldNode, parent: HeldNode): boolean {
    return parent.read_path !== node.read_path && !this.within(node).has(parent.read_path);
  }

  // Every node the root holds at any depth, those under a node before it.
  private held(root: Data): HeldNode[] {
    const nodes: HeldNode[] = [];
    this.eachList(root, list => {
      nodes.push(...list);
      return list;
    });
    return nodes;
  }

  // The node at path taken out of its list and put in the list place chooses, once.
  private moved(path: string, place: (list: HeldNode[], node: HeldNode) => HeldNode[]): ShownOn<Data> {
    return (root, saved) => {
      const node = this.found(root, saved(path));
      if (!node) return root;
      return this.eachList(root, list => place(list.filter(each => each.read_path !== node.read_path), node));
    };
  }

  private kindOf(type: string | undefined): NodeKind | undefined {
    return type === undefined ? undefined : kindOfType(this.kinds, type);
  }

  // Whether a node of type can hold a node of any of types at some depth, as its kind's lists and theirs say.
  private canHold(type: string | undefined, types: readonly string[]): boolean {
    const asked = `${type}:${types.join(',')}`;
    const known = this.#holding.get(asked);
    if (known !== undefined) return known;
    const holding = this.kindHolds(type, types);
    this.#holding.set(asked, holding);
    return holding;
  }

  private kindHolds(type: string | undefined, types: readonly string[]): boolean {
    const seen = new Set<NodeKind>();
    const holds = (kind: NodeKind | undefined): boolean => {
      if (!kind || seen.has(kind)) return false;
      seen.add(kind);
      const held = Object.values(kind.childLists).flat();
      return held.some(each => types.includes(each)) || held.some(each => holds(this.kindOf(each)));
    };
    return holds(this.kindOf(type));
  }

  // held made anew with change made on each list its kind holds nodes in, each node in it walked first.
  private walked(held: HeldNode, change: (list: HeldNode[], key: string) => HeldNode[]): HeldNode {
    const copy: HeldNode = { ...held };
    for (const key of this.listsOf(held.type)) {
      const list = copy[key];
      if (Array.isArray(list)) copy[key] = change((list as HeldNode[]).map(each => this.walked(each, change)), key);
    }
    return copy;
  }

  // The name of the list the node at path is held in now.
  private heldIn(root: Data, path: string): string | undefined {
    let key: string | undefined;
    this.eachList(root, (list, name) => {
      key = key ?? (list.some(each => each.read_path === path) ? name : undefined);
      return list;
    });
    return key;
  }

  // The root with change made on every list naming nodes held elsewhere, as its kinds name them, at any depth.
  private referencesChanged(root: Data, change: (names: HeldNode[]) => HeldNode[]): Data {
    const named = (held: HeldNode): HeldNode => {
      const references = this.kindOf(held.type)?.referenceLists ?? [];
      if (!references.some(key => Array.isArray(held[key]))) return held;
      const copy: HeldNode = { ...held };
      for (const key of references) if (Array.isArray(copy[key])) copy[key] = change(copy[key] as HeldNode[]);
      return copy;
    };
    const top = named(root as unknown as HeldNode);
    return this.walked(top, list => list.map(named)) as unknown as Data;
  }

  private fieldEntered(path: string, field: string, value: string): ShownOn<Data> {
    if (field === 'name') return this.renamed(path, value);
    if (field === 'descriptionText') return this.described(path, value);
    return this.changed(path, node => ({ ...node, [heldAs(field)]: value }));
  }

  // A cell of a node's row, as an outline's example holds one; a node with no row has its field of that name set.
  private cellEntered(path: string, field: string, text: string): ShownOn<Data> {
    return this.changed(path, node => (node.row ? { ...node, row: { ...(node.row as Record<string, string>), [field]: text } } : { ...node, [heldAs(field)]: text }));
  }
}
