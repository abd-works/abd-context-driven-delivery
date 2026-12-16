import type { ExplorerTrees } from './explorer-trees';

// What an edit draws on the trees the moment it is sent, such as a node added, moved or removed, before the graph
// answers it; it is drawn again on every read of the trees until a read made after the edit answered shows it.
export type TreeDrawing = (trees: ExplorerTrees) => ExplorerTrees;

// What the pane says of the edits sent: nothing before the first, Saving while one is unanswered, Saved once all are,
// or why the last one failed.
export type Saving = { state: 'idle' } | { state: 'saving' } | { state: 'saved' } | { state: 'failed'; reason: string };

// How a view sends an edit of the graph: drawn at once, then sent, then drawn as the graph answered it.
export interface EditSending {
  // Draws drawing on the trees at once and sends send. Once it answers, draws answered(answer) in its place, when
  // given, and the trees are read again; when send fails, takes the drawing back and throws the failure.
  sent<T>(drawing: TreeDrawing, send: () => Promise<T>, answered?: (answer: T) => TreeDrawing): Promise<T>;
}

// The same drawing, for an edit that draws nothing on the trees, such as one made where no tree shows.
export const DRAWS_NOTHING: TreeDrawing = (trees) => trees;

type Drawn = { draw: TreeDrawing; answeredAt: number | null };

// The trees as the graph last read them, with every edit drawn on them that no read has shown yet, as the story editor
// draws a card moved before its save answers (the person, 2026-12-16: "THE KG should work like story editor ALL
// changes drawn right away"). Reading the trees again after an edit took 10-18 s on this repository's graph, and for
// that long a node added or moved was not shown, so the person dropped again on places that were gone (card
// 283f5dc7c4af, GitHub #269). Each drawing gives the same trees drawn twice, so a read that shows it already is drawn
// on harmlessly.
export class DrawnEdits {
  #read: ExplorerTrees;
  #drawn: Drawn[] = [];
  #answers = 0;
  #saving: Saving = { state: 'idle' };

  // shown is told the trees to show and what the pane says of the edits, each time either changes.
  constructor(read: ExplorerTrees, private readonly shown: (trees: ExplorerTrees, saving: Saving) => void) {
    this.#read = read;
  }

  // How many edits have answered: a read started now shows each of them, so it is given back to read.
  get answers(): number {
    return this.#answers;
  }

  // The trees a read started once answersBefore edits had answered: the drawings it shows are no longer drawn, and
  // the rest are drawn on it.
  read(trees: ExplorerTrees, answersBefore: number = this.#answers): void {
    this.#read = trees;
    this.#drawn = this.#drawn.filter((each) => each.answeredAt === null || each.answeredAt > answersBefore);
    this.#show();
  }

  // The trees last read, changed, as a branch read into them is; the drawings stay drawn on them.
  readInto(change: (trees: ExplorerTrees) => ExplorerTrees): void {
    this.#read = change(this.#read);
    this.#show();
  }

  async sent<T>(drawing: TreeDrawing, send: () => Promise<T>, answered?: (answer: T) => TreeDrawing): Promise<T> {
    const drawn: Drawn = { draw: drawing, answeredAt: null };
    this.#drawn = [...this.#drawn, drawn];
    this.#saving = { state: 'saving' };
    this.#show();
    try {
      const answer = await send();
      if (answered) drawn.draw = answered(answer);
      drawn.answeredAt = ++this.#answers;
      if (this.#drawn.every((each) => each.answeredAt !== null)) this.#saving = { state: 'saved' };
      this.#show();
      return answer;
    } catch (failure) {
      this.#drawn = this.#drawn.filter((each) => each !== drawn);
      this.#saving = { state: 'failed', reason: failure instanceof Error ? failure.message : String(failure) };
      this.#show();
      throw failure;
    }
  }

  #show(): void {
    this.shown(this.#drawn.reduce((trees, each) => each.draw(trees), this.#read), this.#saving);
  }
}
