import { STORY_MAP_PAGE } from '../../../../cdd_guidance/practices/stories/client/story_editor/story-map-page';

// The Story UI pane: the Story UI editor's own page, framed under the guidance panel and served by the page's server, so
// its edits go through the same cdd server as every other pane. It is framed rather than drawn into the page because its
// stylesheet and theme set the whole document's look. The page's own query goes with it: ?chat= names the chat its
// failures are told to, and ?project= the project whose story map it opens.
export function StoryUiPane() {
  return <iframe className="story-ui-pane" title="Story UI" src={`${STORY_MAP_PAGE}/${window.location.search}`} />;
}
