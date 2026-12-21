import { CddNotReadError } from '@cdd/cdd-shared';
import type { ChatData } from '../../../harness/chat/web/generated/chat';
import { useFixSending } from './generated/fix-sending-views';
import type { FixSendingClientGenerated, FixSendingData } from './generated/fix-sending';

type FixSendingViewProps = {
  fixSending: FixSendingClientGenerated;
  onChoose: (chat: string) => void;
  onTurn: (isOn: boolean) => void;
};

export const NO_CHAT_CONNECTED = 'No chat connected: load the cdd-board mod in a chat to send commands';

// Where every window's messages go, on the guidance panel's last line: the Send directly switch, reading "through you"
// while a message waits in the chat's prompt for the person to edit and send, "direct to chat" while it is sent; then
// the chat chosen for them, picked from the chats checking in, a chat running a turn marked busy. Started from the CDD
// Kanban's ChatPickerView; drawn from FixSending (space/session/fix_sending.py), so the CDD Kanban's own picker and
// switch show the same. Hidden until FixSending is read.
export function FixSendingView({ fixSending, onChoose, onTurn }: FixSendingViewProps) {
  const sending = readOf(useFixSending(fixSending));
  if (!sending) return null;
  const isDirect = sending.sends_directly;
  return (
    <div className="fix-sending-view">
      <button
        type="button"
        className="fix-sending"
        aria-pressed={isDirect}
        title={isDirect ? 'Fixes, comments and every other message are sent to the chat: press to put them in its prompt to edit first' : "Fixes, comments and every other message go into the chat's prompt to edit and send: press to send them to the chat"}
        onClick={() => onTurn(!isDirect)}
      >
        {isDirect ? '⇢ direct to chat' : '✎ through you'}
      </button>
      {sending.chats.length ? (
        <select className="chat-picker" aria-label="Chat to send messages to" title="The chat every window's messages, fixes and comments go to" value={sending.chat?.id ?? ''} onChange={(event) => onChoose(event.target.value)}>
          {sending.chat ? null : <option value="">Pick a chat</option>}
          {sending.chats.map((chat) => (
            <option key={chat.id} value={chat.id} title={chat.id}>
              {shownName(chat, sending.chats)}
            </option>
          ))}
        </select>
      ) : (
        <span className="chat-missing" role="status">{NO_CHAT_CONNECTED}</span>
      )}
    </div>
  );
}

// A chat goes by its own name; two chats of one name also show the start of their ids, and a chat running a turn is
// marked busy.
function shownName(chat: ChatData, chats: ChatData[]): string {
  const own = chat.name || chat.id;
  const isShared = chats.some((other) => other.id !== chat.id && (other.name || other.id) === own);
  const named = isShared ? `${own} (${chat.id.slice(0, SHOWN_CHAT_ID)})` : own;
  return chat.is_busy ? `${named} (busy)` : named;
}

const SHOWN_CHAT_ID = 8;

// What FixSending last answered; none until it is read.
function readOf(fixSending: FixSendingClientGenerated): FixSendingData | null {
  try {
    return fixSending.toJSON();
  } catch (notRead) {
    if (notRead instanceof CddNotReadError) return null;
    throw notRead;
  }
}
