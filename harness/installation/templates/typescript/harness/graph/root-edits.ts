// The edits a page makes on the root it shows whole, such as the Story UI's on its story map, the same for every
// practice's page that shows one: each edit answers the root as the session's knowledge graph holds it once the edit is
// made; one that fails leaves the root as it was and says why, and is kept with its failure, whose Retry shows the root
// again and repeats it, so the node it names by path is found where the graph holds it now. While an edit is under way
// the page's reads wait (RootReadCalls.editing). Written by the CDD installer into the language adapters from
// harness/installation/templates/typescript/harness/graph/root-edits.ts: change the template, not this.
import { useCallback, useEffect, useState, useSyncExternalStore } from 'react';

import type { FailureFixData } from '../../cdd-page-failures';
import type { NodePlaces } from './drawn-edits';
import type { RefusedEntries } from './node-view';
import { useRootReading, type RootFollowing, type RootRead, type RootReadApi, type RootReadCalls, type RootReadFailures, type RootShown } from './root-reading';

// An edit a view makes: a call on a node, or on the root, that answers the root as its file now holds it; none when
// it was refused, the refusal shown already.
export type RootChange<Root> = () => Promise<Root | null>;

// The root, as an edit of it needs it: read again through its own tool, a read taken on, and whether an edit made on
// it is still saving.
export interface RootEdited<Self> {
  readonly isSavingAny: boolean;
  show(): Promise<Self | null>;
  takeOn(read: Self): unknown;
}

// How a page's edits of its root fail and are repeated: the page named in each failure, such as 'the Story UI'; the
// edit a Retry repeats after thrown, such as only the move of a node added whose move into place was refused; and
// whether a failure was met only because the server was away, so the edit is repeated by itself once it answers.
export interface RootEditsRepeated<Root> {
  page: string;
  repeatedAfter(thrown: unknown, change: RootChange<Root>): RootChange<Root>;
  isServerAway(failure: string): boolean;
}

// The change saved on the root, shown again first when showFirst, as a Retry asks: a change names its nodes by path, so
// repeating it on the root shown again saves it.
async function savedOnTheRootShownAgain<Root extends RootEdited<Root>>(root: Root, change: RootChange<Root>, showFirst: boolean): Promise<Root | null> {
  if (showFirst) {
    const read = await root.show();
    if (read && read !== root) root.takeOn(read);
  }
  return change();
}

// What the page hands every edit to (edit), settled true when the root's file kept it; the Retry of a failure shown,
// none when the failure is not an edit's; and the repeat made once the server answers again, none unless the last
// refusal was the server being away.
export function useRootEdits<Api extends RootReadApi, Root extends RootEdited<Root>>(root: Root | null, calls: RootReadCalls<Api>, repeated: RootEditsRepeated<Root>) {
  const [refused, setRefused] = useState<{ change: RootChange<Root>; failure: string } | null>(null);
  // A refused save has shown its failure already; the edit is kept with it for its Retry.
  const keptWithItsFailure = useCallback((change: RootChange<Root>) => {
    const failure = calls.failures.shown;
    if (failure) setRefused({ change, failure });
  }, [calls]);
  const save = useCallback(async (change: RootChange<Root>, showFirst: boolean): Promise<boolean> => {
    if (!root) return false;
    const { failures, editing } = calls;
    editing.current = true;
    try {
      const answered = await savedOnTheRootShownAgain(root, change, showFirst);
      if (!answered) keptWithItsFailure(change);
      return !!answered;
    } catch (thrown) {
      failures.failWith(thrown, `An edit in ${repeated.page}`);
      keptWithItsFailure(repeated.repeatedAfter(thrown, change));
      return false;
    } finally {
      editing.current = root.isSavingAny;
    }
  }, [root, calls, keptWithItsFailure, repeated]);
  const edit = useCallback((change: RootChange<Root>) => save(change, false), [save]);
  // The failure stays shown while Retry saves, so a node dropped stays where it was dropped until the root shows it.
  const repeat = async (change: RootChange<Root>) => {
    if (await save(change, true)) {
      setRefused(null);
      calls.failures.dismiss();
    }
  };
  const retryOf = (failure: string | null) => (refused && refused.failure === failure ? () => repeat(refused.change) : null);
  const repeatOnceServerAnswers = refused && repeated.isServerAway(refused.failure) ? () => void repeat(refused.change) : null;
  return { edit, retryOf, repeatOnceServerAnswers };
}

// Where a page's failures go, as its failure band shows them: the failure shown and the fix a chat is making of it, both
// heard as they change; whether the person sent it to the chat already; and sending it to the chat again.
export interface RootPageFailures extends RootReadFailures {
  readonly fix: FailureFixData | null;
  readonly isSentByHand: boolean;
  readonly subscribe: (listener: () => void) => () => void;
  sendShownToChat(): Promise<void>;
}

// What a page's reads and edits share, made once for its failures, with what the person typed in every refused edit on
// the page's node views (RefusedEntries).
export interface RootPageCalls<Api extends RootReadApi> extends RootReadCalls<Api> {
  failures: RootPageFailures;
  refusedEntries: RefusedEntries;
}

// The page of a root shown whole, the same for every practice's page that shows one: the root read as reading says,
// its edits made and repeated as repeated says, and what its failure band offers: the failure shown and its fix, a
// Retry that saves a refused edit again or reads a failed read again, sending the failure to the chat again, and
// dismissing it, which lets go of what the person typed in every edit it refused, each field showing the root again.
// What the person typed in a refused edit follows its node where an answer moves it (the root's record of places).
export function useRootPage<Api extends RootReadApi, Root extends RootShown<Root, Started> & RootEdited<Root> & { readonly places: NodePlaces }, Changed extends { practice: string }, Started = unknown>(
  file: string | null,
  calls: RootPageCalls<Api>,
  reading: RootRead<Api, Root>,
  repeated: RootEditsRepeated<Root>,
  following: RootFollowing<Api, Changed> | null,
) {
  const { failures, refusedEntries, serverAnswered } = calls;
  const failure = useSyncExternalStore(failures.subscribe, () => failures.shown);
  const fix = useSyncExternalStore(failures.subscribe, () => failures.fix);
  const sentToChat = useSyncExternalStore(failures.subscribe, () => failures.isSentByHand);
  const { root, failedRead, catchingUp, followed, readAgain } = useRootReading(file, calls, reading, following);
  const { edit, retryOf, repeatOnceServerAnswers } = useRootEdits(root, calls, repeated);
  useEffect(() => { serverAnswered.current = repeatOnceServerAnswers ?? (() => {}); });
  useEffect(() => (root ? refusedEntries.namedBy(root.places) : undefined), [root, refusedEntries]);
  const retry = retryOf(failure) ?? (failure !== null && failure === failedRead ? readAgain : null);
  const sendToChat = () => void failures.sendShownToChat();
  const dismissFailure = () => { failures.dismiss(); refusedEntries.letGo(); };
  return { root, failure, fix, edit, retry, sendToChat, sentToChat, catchingUp, dismissFailure, refusedEntries, followed };
}
