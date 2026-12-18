// How the Story UI draws a story's acceptance tests, kept by hand in its presentation of Stories nodes. They are not
// edited here: each is a link that opens the file in the chat bar's file viewer of the chat chosen for messages.
export function AcceptanceTestsView({ files, onOpen }: { files: string[]; onOpen: (path: string) => void }) {
  if (!files.length) return null;
  return (
    <div className="acceptance-tests-section">
      <div className="section-heading"><span>Acceptance tests</span></div>
      <ul className="acceptance-test-links">
        {files.map((file) => (
          <li key={file}>
            <button type="button" className="acceptance-test-link" title="Open in the chat bar's file viewer" onClick={(e) => { e.stopPropagation(); onOpen(file); }}>{file}</button>
          </li>
        ))}
      </ul>
    </div>
  );
}
