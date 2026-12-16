import type { ExplorerTrees } from './explorer-trees';

// What an edit draws on the trees the moment it is sent, such as a node added, moved or removed, before the graph
// answers it; it is drawn again on every read of the trees until a read made after the edit answered shows it.
export type TreeDrawing = (trees: ExplorerTrees) => ExplorerTrees;

// What the pane says of the edits sent: nothing before the first, Saving while one is unanswered, Saved once all are,
// or why the last one failed, until the next is sent.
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

// A read of the trees, numbered when it starts, with how many edits had answered then: each of them it shows.
export type ReadStarted = { number: number; answersBefore: number };

// The trees as the graph last read them, with every edit drawn on them that no read has shown yet, as the story editor
// draws a card moved before its save answers (the person, 2026-12-16: "THE KG should work like story editor ALL
// changes drawn right away"). Reading the trees again after an edit took 10-18 s on this repository's graph, and for
// that long a node added or moved was not shown, so the person dropped again on places that were gone (card
// 283f5dc7c4af, GitHub #269). Each drawing gives the same trees drawn twice, so a read that shows it already is drawn
// on harmlessly. Every edit starts a read of its own, so reads answer out of order: one that started before the read
// shown now is dropped, since it would draw over the newer trees and take away a node just added or moved (card
// a3baa9fdbf12).
export class DrawnEdits {
  #read: ExplorerTrees;
  #drawn: Drawn[] = [];
  #answers = 0;
  #readsStarted = 0;
  #readShown = 0;
  #saving: Saving = { state: 'idle' };

  // shown is told the trees to show and what the pane says of the edits, each time either changes.
  constructor(read: ExplorerTrees, private readonly shown: (trees: ExplorerTrees, saving: Saving) => void) {
    this.#read = read;
  }

  // A read of the trees starting now, given back to read with the trees it answers.
  reading(): ReadStarted {
    return { number: ++this.#readsStarted, answersBefore: this.#answers };
  }

  // The trees the read started answered: the drawings it shows are no longer drawn, and the rest are drawn on it. A
  // read that started before the one shown now is dropped.
  read(trees: ExplorerTrees, started: ReadStarted): void {
    if (started.number < this.#readShown) return;
    this.#readShown = started.number;
    this.#read = trees.withFirstIdsOf(this.#drawnOnRead());
    this.#drawn = this.#drawn.filter((each) => each.answeredAt === null || each.answeredAt > started.answersBefore);
    this.#show();
  }

  // The trees last read, changed, as a branch read into them is; the drawings stay drawn on them. A branch read is
  // numbered as a whole read is: one that started before the read shown now is dropped, since its children are older
  // than those trees and would take away a node an answered edit added (card bb0bf9742c04).
  readInto(change: (trees: ExplorerTrees) => ExplorerTrees, started: ReadStarted): void {
    if (started.number < this.#readShown) return;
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
      // A failure stays said until the next edit is sent, so an edit answering after it never hides it.
      if (!this.#hasFailed() && this.#drawn.every((each) => each.answeredAt !== null)) this.#saving = { state: 'saved' };
      this.#show();
      return answer;
    } catch (failure) {
      this.#drawn = this.#drawn.filter((each) => each !== drawn);
      this.#saving = { state: 'failed', reason: failure instanceof Error ? failure.message : String(failure) };
      this.#show();
      throw failure;
    }
  }

  // Whether the pane says an edit failed; read through a call, since the edit's own send may have changed it meanwhile.
  #hasFailed(): boolean {
    return this.#saving.state === 'failed';
  }

  #show(): void {
    this.shown(this.#drawnOnRead(), this.#saving);
  }

  #drawnOnRead(): ExplorerTrees {
    return this.#drawn.reduce((trees, each) => each.draw(trees), this.#read);
  }
}
