// The failure across the top of a Story UI page, drawn only (layer 6): what failed, how far its fix has come, and the
// buttons the page hands it.
import { FIX_STAGES_SAID, type FailureFixData } from '@cdd/cdd-page-failures';

// The failure across the top of the page: red as it happened; yellow while the chat that was sent it fixes it, with the
// root cause once the chat finds it; green once fixed, saying to reload or install again when that is what it needs.
// A refused edit can be retried from it; on a page a chat opened, Fix with AI Chat sends the failure to that chat again.
export type FailureBandProps = {
  failure: string;
  fix: FailureFixData | null;
  onDismiss: () => void;
  onRetry?: (() => void) | null;
  onSendToChat: (() => void) | null;
  sentToChat: boolean;
};

export function FailureBandView({ failure, fix, onDismiss, onRetry, onSendToChat, sentToChat }: FailureBandProps) {
  const stage = fix?.state ?? '';
  const band = stage === 'fixing' ? 'fixing' : stage ? 'fixed' : 'failed';
  return (
    <div className={`edit-failure ${band}`} role="alert" data-fix={stage || 'none'}>
      <span className={`status-dot ${band === 'failed' ? 'error' : band}`} />
      <span className="failure-band-text">
        <span>{failure}</span>
        {FIX_STAGES_SAID[stage] && <span className="failure-fix-stage">{FIX_STAGES_SAID[stage]}</span>}
        {fix?.root_cause && <span className="failure-root-cause">Root cause: {fix.root_cause}</span>}
        {fix?.note && <span className="failure-fix-note">{fix.note}</span>}
        {sentToChat && <span className="failure-sent-to-chat">Sent to the chat.</span>}
      </span>
      {stage === 'reload' && <button type="button" className="toolbar-btn" onClick={() => location.reload()}>Reload</button>}
      {onRetry && <button type="button" className="toolbar-btn" title="Show the map again and repeat the edit" onClick={onRetry}>Retry</button>}
      {onSendToChat && <button type="button" className="toolbar-btn" title="Send this failure to the chat that opened the page, to fix it" onClick={onSendToChat}>Fix with AI Chat</button>}
      <button type="button" className="toolbar-btn" onClick={onDismiss}>Dismiss</button>
    </div>
  );
}
