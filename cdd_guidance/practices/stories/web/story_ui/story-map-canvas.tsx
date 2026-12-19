// The Story UI's presentation of a story map page's canvas (layer 6): the toolbar, what the cdd server is catching up on or saving, the map, and the formats it is saved in. It reads and edits the map only through
// the Stories sub-type's page (useStoryMapPage) and the base's root hooks, and keeps how the person is looking at the
// map (the view, scenarios shown, scope, widths), which is no node's state.
import { useCallback, useContext, useEffect, useMemo, useState } from 'react';

import { EditsSentThrough, SavingView } from '@cdd/harness/graph/node-edits-views';
import { NodeViewPartsFor, RefusedEntriesKeptBy } from '@cdd/harness/graph/node-view';
import { NamingContext, useEnteredEdits, useNodeBeingNamed, useRootShown, type PageEdit } from '@cdd/harness/graph/root-shown-whole';
import type { EpicData } from '@practices/stories/web/generated/model/epic';
import type { IncrementData } from '@practices/stories/web/generated/model/increment';
import { MapChosenContext, useMapChosen } from '@practices/stories/web/map-chosen';
import { useMapOpened, type MapOpened, type MapOpenedChange } from '@practices/stories/web/map-opened';
import { scenariosFilesOpened, ScenariosFilesContext } from '@practices/stories/web/scenarios-files';
import { epicsShown, storiesShown } from '@practices/stories/web/stories-on-the-map';
import type { StoryMapClient } from '@practices/stories/web/story-map-client';
import { useStoryMapPage, type ChangesFollowing, type PageFailures, type StoryMapPage } from '@practices/stories/web/story-map-page';
import { WaitShownView } from '@practices/stories/web/story-map-progress';
import { OnMapContext, PageFramingContext } from '@practices/stories/web/story-map-shown';

import { useCanvasPanning, type CanvasPanning } from './canvas-panning';
import { lanes } from './lanes';
import { StoryHierarchyView } from './story-hierarchy';
import { StoryMapToolbarShown } from './toolbar';
import { NARROWEST_STORY_WIDTH, useColumnWidths, useStoryWidths } from './widths';

// How the person is looking at the map: the map or its increments, scoped to the ticket or whole; whether scenarios show
// is the stages' (useScenariosShown). Which cards are open and which lanes folded are the Stories sub-type's (web/map-opened.ts).
export function useStoryMapViewState() {
  const [viewMode, setViewMode] = useState<'map' | 'increment'>('map');
  // A map opened on a ticket shows the part its session covers until the person asks for the whole map.
  const [scoped, setScoped] = useState(true);
  const toggleViewMode = useCallback(() => setViewMode((mode) => (mode === 'map' ? 'increment' : 'map')), []);
  return {
    viewMode,
    scoped,
    ...useStoryWidths(),
    toggleViewMode,
    toggleScoped: () => setScoped((isScoped) => !isScoped),
  };
}

interface StoryMapShownViewProps {
  // The Stories file to open, from the page's ?file= link; none follows the session open in the project.
  file: string | null;
  // Where the page's failures go: the error icon of the guidance page that frames it; with the chat the page was opened
  // beside (its ?chat= link), whose file viewer shows a story's acceptance tests, empty for a page no chat opened.
  failures: PageFailures;
  // How the page is told the edits of its session's graph; none, as for a page test that tells it no edit, reads the
  // map again only for a file changed by hand.
  following?: ChangesFollowing | null;
}

// The story map a page shows: loading, or drawn whole with its toolbar and what it is saving; a read that fails is said
// on the framing page's error icon, and the page reads again until one answers.
export function StoryMapShownView({ file, failures, following = null }: StoryMapShownViewProps) {
  const { client, edit, showInChat, catchingUp, notThere, refusedEntries, followed, failed } = useStoryMapPage(file, failures, following);
  const { viewMode, toggleViewMode, scoped, toggleScoped, hugTitles, toggleHugTitles, storyWidth, setStoryWidth } = useStoryMapViewState();
  const panning = useCanvasPanning();

  if (!client && notThere) return <NoStoryMapView said={notThere} />;
  if (!client) {
    return (
      <>
        {catchingUp && <CatchingUpView said={catchingUp} />}
        {/* A first load that runs long shows what the server is doing, as a long save does on the canvas. */}
        <WaitShownView waiting waitingFor="Loading the story map" />
        <div className="loading"><span className="status-dot pending" />Loading story map…</div>
      </>
    );
  }
  return <StoryMapCanvasView client={client} edit={edit} showInChat={showInChat} catchingUp={catchingUp} refusedEntries={refusedEntries} followed={followed} failed={failed} viewMode={viewMode} toggleViewMode={toggleViewMode} scoped={scoped} toggleScoped={toggleScoped} hugTitles={hugTitles} toggleHugTitles={toggleHugTitles} storyWidth={storyWidth} setStoryWidth={setStoryWidth} panning={panning} />;
}

type StoryMapCanvasProps = Omit<StoryMapPage, 'client' | 'notThere'> & Pick<ReturnType<typeof useStoryMapViewState>, 'viewMode' | 'toggleViewMode' | 'scoped' | 'toggleScoped' | 'hugTitles' | 'toggleHugTitles' | 'storyWidth' | 'setStoryWidth'> & {
  client: StoryMapClient;
  panning: CanvasPanning;
};

type StoryMapToolbarProps = Pick<StoryMapCanvasProps, 'viewMode' | 'toggleViewMode' | 'scoped' | 'toggleScoped' | 'hugTitles' | 'toggleHugTitles' | 'storyWidth' | 'setStoryWidth'> & {
  opened: MapOpened;
  change: MapOpenedChange;
  map: StoryMapClient;
  epics: EpicData[];
  increments: IncrementData[];
};

function StoryMapToolbar({ map, epics, increments, viewMode, toggleViewMode, scoped, toggleScoped, hugTitles, toggleHugTitles, storyWidth, setStoryWidth, opened, change }: StoryMapToolbarProps) {
  // Every epic and sub-epic card, and every story under them.
  const cards = epics.flatMap((epic) => [epic.read_path, ...lanes(epic).map((sub) => sub.read_path)]);
  const stories = epics.flatMap((epic) => storiesShown(epic).map((story) => story.read_path));
  // What Expand All and Collapse All show is the Stories sub-type's (MapOpened.everythingShown, everythingFolded).
  const expandAll = () => change((was) => was.everythingShown(cards, increments, stories));
  const collapseEverything = () => change((was) => was.everythingFolded(epics));
  // Edit Descriptions shows every epic's and sub-epic's description, or hides them all once every one shows.
  const descriptionsShown = opened.allOpen(cards);
  const toggleDescriptions = () => change((was) => (descriptionsShown ? was.closing(cards) : was.opening(cards)));
  return (
    <StoryMapToolbarShown
      file={map.file}
      increments={{ isOn: viewMode === 'increment', onToggle: toggleViewMode }}
      ticketScope={map.client.scope.length > 0 ? { isOn: scoped, onToggle: toggleScoped } : null}
      onExpandAll={expandAll}
      onCollapseAll={collapseEverything}
      descriptions={{ isOn: descriptionsShown, onToggle: toggleDescriptions }}
      hugTitles={{ isOn: hugTitles, onToggle: toggleHugTitles }}
      storyWidth={storyWidth}
      narrowest={NARROWEST_STORY_WIDTH}
      onStoryWidth={setStoryWidth}
    />
  );
}

// The session has no story map where it writes one: said in the server's words, with how to make one, in place of a
// load that would never end (card f346f7bd3d15). The page reads no more until it is opened again.
function NoStoryMapView({ said }: { said: string }) {
  return (
    <div className="loading" role="status" aria-label="The session has no story map">
      <p>{said}.</p>
      <p>Make one with the Stories story map fidelity: ask the chat to generate the story map, then open the Story UI again.</p>
    </div>
  );
}

// The map the page shows is behind edits the cdd server has not caught up with: said plainly, in the server's words,
// until a read brings the map (card 15cabd7b3499).
function CatchingUpView({ said }: { said: string }) {
  return <div className="catching-up" role="status" aria-label="The story map is catching up"><span className="status-dot pending" />{said}</div>;
}

// What the page says of the edits sent, as every node view says it (SavingView), and, while the map answers that the
// edits wait in the change log (StoryMap.edits_wait: a format active for it could not write, as on a file changed by
// hand), that they wait there, whether the page has sent an edit since it opened or one is saving or was refused: Python
// tells the chat and answers the map with that format red in the guidance panel, so the page never says they are saved.
function MapSavingView({ map }: { map: StoryMapClient }) {
  const waits = map.client.editsWait;
  const saving = map.saving;
  const framing = useContext(PageFramingContext);
  // An edit not saved goes to the guidance page's error icon and is not drawn here.
  const saidOnPanel = saving.state === 'failed';
  useEffect(() => {
    if (saving.state === 'failed') framing.say(`Not saved in the Story UI: ${saving.reason}`);
  }, [framing, saving]);
  return (
    <div className="status-rail">
      {!(waits && saving.state === 'saved') && !saidOnPanel && <SavingView saving={saving} />}
      {waits && <p className="edit-saving is-saving" role="status" data-testid="edit-waits">waits in the change log: press its format in the guidance panel to write it</p>}
    </div>
  );
}

function StoryMapCanvasView(props: StoryMapCanvasProps) {
  const { client, edit, showInChat, catchingUp, refusedEntries, viewMode, hugTitles, storyWidth, panning } = props;
  const map = useRootShown(client);
  const { shown, naming } = useNodeBeingNamed(map, edit);
  const epics = epicsShown(shown, props.scoped);
  // The whole map, whatever the scope shown, so showing more of it never reads as a node landing in a folded lane.
  // While the Story UI is synced with other panes, the nodes opened and closed in one open and close in the other.
  const framing = useContext(PageFramingContext);
  const { opened, change } = useMapOpened(map, shown.epics, props.failed, undefined, framing);
  // The node chosen, pressed here or chosen in a pane the Story UI follows (the Stories sub-type's useMapChosen).
  const chosen = useMapChosen(shown, shown.epics, change);
  const columnWidths = useColumnWidths(opened.folded);
  const scenariosFiles = useMemo(() => scenariosFilesOpened(map, props.followed), [map, props.followed]);
  // The map's sending, lent to every node view on the canvas, and the entry hook it draws each of their edits from.
  const { sending, parts } = useEnteredEdits(client, edit);

  return (
    <main className="story-map-workspace">
      <StoryMapToolbar {...props} map={map} epics={epics} increments={shown.increments} opened={opened} change={change} />
      {map.client.refusal && <div className="edit-refusal" role="note">Read only: {map.client.refusal}</div>}
      {catchingUp && <CatchingUpView said={catchingUp} />}
      {/* A save that runs long shows what the server is doing in the message area. */}
      <WaitShownView waiting={map.saving.state === 'saving'} waitingFor="Saving" />
      <div ref={panning.canvasRef} className="story-map-canvas" style={{ cursor: panning.isPanning ? 'grabbing' : 'grab' }} onMouseDown={panning.onMouseDown} onContextMenu={panning.onContextMenu}>
        <ScenariosFilesContext.Provider value={scenariosFiles}>
          <NodeViewPartsFor practice="stories" parts={parts}>
            <RefusedEntriesKeptBy entries={refusedEntries}>
            <EditsSentThrough sending={sending}>
              <OnMapContext.Provider value={map}>
              <NamingContext.Provider value={naming}>
              <MapChosenContext.Provider value={chosen}>
              <StoryHierarchyView map={map} epics={epics} increments={shown.increments} opened={opened} change={change} showIncrements={viewMode === 'increment'} hugTitles={hugTitles} storyWidth={storyWidth} edit={edit} onOpenFile={showInChat} columnWidths={columnWidths} />
              </MapChosenContext.Provider>
              </NamingContext.Provider>
              </OnMapContext.Provider>
            </EditsSentThrough>
            </RefusedEntriesKeptBy>
          </NodeViewPartsFor>
        </ScenariosFilesContext.Provider>
      </div>
      <MapSavingView map={map} />
    </main>
  );
}
