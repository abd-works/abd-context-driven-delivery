// The Story UI page's own views (layer 7): how the page is told its session's edits, framed in the guidance page or
// opened alone, and what it draws when a view fails. The map itself, its reading, its edits and its drawing, is the
// Stories web package's (its sub-type and its Story UI presentation); the page only hands it the file, the failures
// and its frame.
import { Component, type ErrorInfo, type ReactNode } from 'react';

import { followedAlone, PageFramingContext, ScenariosShownContext, type ChangesFollowing } from '@practices/stories/web';
import { StoryMapShownView } from '@practices/stories/web/story_ui';

import type { StoryMapFailures } from './story-map-failures';
import { FRAMING_PAGE, useScenariosShownByFrame } from './story-map-framing';

export type { ChangesFollowing };

// How the page is told the edits of its session's graph: the page framing it hands on its one following of the graph,
// as the Graph app does; a page opened alone follows the session of the map it shows itself.
export const CHANGES_FOLLOWED: ChangesFollowing = (api, session, failed) => (FRAMING_PAGE.isFramed ? FRAMING_PAGE : followedAlone(api, session, failed));

interface StoryMapWorkspaceViewProps {
  // The Stories file to open, from the page's ?file= link; none follows the session open in the project.
  file: string | null;
  // What failed on the page, shown here and sent to the chat the page was opened beside (its ?chat= link).
  failures: StoryMapFailures;
  // How the page is told the edits of its session's graph (CHANGES_FOLLOWED); none, as for a page test that tells it
  // no edit, reads the map again only for a file changed by hand.
  following?: ChangesFollowing | null;
}

// The page: the story map drawn whole, told by the frame around it whether scenarios show and where to say what it has
// to say.
export function StoryMapWorkspaceView({ file, failures, following = null }: StoryMapWorkspaceViewProps) {
  const scenariosShown = useScenariosShownByFrame();
  return (
    <PageFramingContext.Provider value={FRAMING_PAGE}>
      <ScenariosShownContext.Provider value={scenariosShown}>
        <StoryMapShownView file={file} failures={failures} following={following} />
      </ScenariosShownContext.Provider>
    </PageFramingContext.Provider>
  );
}

// A view that throws would otherwise leave an empty page, so the person sees what broke, and the chat that opened the
// page is told, as every other failure is.
export class StoryMapFailureView extends Component<{ failures: StoryMapFailures; children: ReactNode }, { failure: string }> {
  state = { failure: '' };

  static getDerivedStateFromError(error: unknown) {
    return { failure: error instanceof Error ? error.message : String(error) };
  }

  componentDidCatch(error: unknown, failedComponents: ErrorInfo) {
    this.props.failures.failWith(error, `A Story UI view failed to draw:${failedComponents.componentStack ?? ''}`);
  }

  render() {
    if (!this.state.failure) return this.props.children;
    return (
      <div className="loading" role="alert">
        <span className="status-dot error" />The Story UI page failed: {this.state.failure}
        <button type="button" className="toolbar-btn" onClick={() => location.reload()}>Reload</button>
      </div>
    );
  }
}
