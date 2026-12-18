// The Story UI's presentation of a story map page's canvas (layer 6): the toolbar, the failure band, what the cdd
// server is catching up on or saving, the map, and the formats it is saved in. It reads and edits the map only through
// the Stories sub-type's page (useStoryMapPage) and the base's root hooks, and keeps how the person is looking at the
// map (the view, scenarios shown, scope, widths), which is no node's state.
import { useCallback, useContext, useEffect, useMemo, useState } from 'react';

import { EditsSentThrough, SavingView } from '@cdd/harness/graph/node-edits-views';
import { NodeViewPartsFor, RefusedEntriesKeptBy } from '@cdd/harness/graph/node-view';
import { NamingContext, useEnteredEdits, useNodeBeingNamed, useRootShown, type PageEdit } from '@cdd/harness/graph/root-shown-whole';
import type { EpicData } from '@practices/stories/web/generated/model/epic';
import type { IncrementData } from '@practices/stories/web/generated/model/increment';
import { useMapOpened, type MapOpened, type MapOpenedChange } from '@practices/stories/web/map-opened';
import { scenariosFilesOpened, ScenariosFilesContext } from '@practices/stories/web/scenarios-files';
import { epicsShown, storiesShown } from '@practices/stories/web/stories-on-the-map';
import type { StoryMapClient } from '@practices/stories/web/story-map-client';
import { useStoryMapPage, type ChangesFollowing, type PageFailures, type StoryMapPage } from '@practices/stories/web/story-map-page';
import { WaitShownView } from '@practices/stories/web/story-map-progress';
import { OnMapContext, PageFramingContext, useScenariosShown } from '@practices/stories/web/story-map-shown';

import { useCanvasPanning, type CanvasPanning } from './canvas-panning';
import { FailureBandView } from './failure-band';
import { FormatBadges } from './format-badges';
import { lanes } from './lanes';
import { StoryHierarchyView } from './story-hierarchy';
import { StoryMapToolbarShown, useColorMode, type ColorMode } from './toolbar';
import { NARROWEST_STORY_WIDTH, useColumnWidths, useStoryWidths } from './widths';

// How the person is looking at the map: the map or its increments, with or without scenarios, scoped to the ticket or
// whole. Which cards are open and which lanes folded are the Stories sub-type's (web/map-opened.ts).
export function useStoryMapViewState() {
  const [viewMode, setViewMode] = useState<'map' | 'increment'>('map');
  const [showScenarios, setShowScenarios] = useState(false);
  // A map opened on a ticket shows the part its session covers until the person asks for the whole map.
  const [scoped, setScoped] = useState(true);
  const toggleViewMode = useCallback(() => setViewMode((mode) => (mode === 'map' ? 'increment' : 'map')), []);
  return {
    viewMode,
    showScenarios,
    scoped,
    ...useStoryWidths(),
    toggleViewMode,
    toggleShowScenarios: () => setShowScenarios((shown) => !shown),
    toggleScoped: () => setScoped((isScoped) => !isScoped),
  };
}

// The standing Python gives a format active and holding every change (FormatState.standing).
const CAUGHT_UP = 'caught-up';

// One badge for each format the fidelity of the open file offers, coloured by where it stands against the session
// graph's change log: green when it is active and has written every change, yellow when it is active and some wait,
// red when its last write failed, grey when it is off, with the changes it has not written. Clicking a format that is
// off, behind or failed activates it, which writes every change it is missing; clicking one caught up turns it off.
// The chat bar's chips show the same choice.
// The formats the story map is saved in, drawn by FormatBadges: a press on a format holding every change turns it off,
// on any other writes what it is behind.
function FormatBadgesView({ map, edit }: { map: StoryMapClient; edit: PageEdit<StoryMapClient> }) {
  return (
    <FormatBadges badges={map.client.formatStates.map((state) => {
      // Python's standing says whether the format holds every change, and so whether a press turns it off.
      const caughtUp = state.standing === CAUGHT_UP;
      return {
        format: state.format,
        standing: state.standing,
        said: state.said,
        isOn: state.active,
        behind: state.behind,
        onPress: () => void edit(() => (caughtUp ? map.chooseFormat(state.format, false) : map.writeFormat(state.format))),
      };
    })} />
  );
}

interface StoryMapShownViewProps {
  // The Stories file to open, from the page's ?file= link; none follows the session open in the project.
  file: string | null;
  // What failed on the page, shown here and sent to the chat the page was opened beside (its ?chat= link), whose file
  // viewer also shows a story's acceptance tests; that chat is empty for a page no chat opened.
  failures: PageFailures;
  // How the page is told the edits of its session's graph; none, as for a page test that tells it no edit, reads the
  // map again only for a file changed by hand.
  following?: ChangesFollowing | null;
}

// The story map a page shows: loading, failed, or drawn whole with its toolbar, its failures and what it is saving.
export function StoryMapShownView({ file, failures, following = null }: StoryMapShownViewProps) {
  const { client, failure, fix, edit, retry, sendToChat, sentToChat, showInChat, catchingUp, dismissFailure, refusedEntries, followed, failed } = useStoryMapPage(file, failures, following);
  const { viewMode, toggleViewMode, scoped, toggleScoped, showScenarios, hugTitles, toggleHugTitles, storyWidth, setStoryWidth, toggleShowScenarios } = useStoryMapViewState();
  const { theme, setTheme } = useColorMode();
  const panning = useCanvasPanning();

  if (!client) {
    return failure
      ? <FailureBandView failure={failure} fix={fix} onDismiss={dismissFailure} onRetry={retry} onSendToChat={sendToChat} sentToChat={sentToChat} />
      : <>
          {catchingUp && <CatchingUpView said={catchingUp} />}
          {/* A first load that runs long shows what the server is doing, as a long save does on the canvas. */}
          <WaitShownView waiting={!failure} waitingFor="Loading the story map" />
          <div className="loading"><span className="status-dot pending" />Loading story map…</div>
        </>;
  }
  return <StoryMapCanvasView client={client} failure={failure} fix={fix} edit={edit} retry={retry} sendToChat={sendToChat} sentToChat={sentToChat} showInChat={showInChat} catchingUp={catchingUp} dismissFailure={dismissFailure} refusedEntries={refusedEntries} followed={followed} failed={failed} viewMode={viewMode} toggleViewMode={toggleViewMode} scoped={scoped} toggleScoped={toggleScoped} showScenarios={showScenarios} toggleShowScenarios={toggleShowScenarios} hugTitles={hugTitles} toggleHugTitles={toggleHugTitles} storyWidth={storyWidth} setStoryWidth={setStoryWidth} theme={theme} setTheme={setTheme} panning={panning} />;
}

type StoryMapCanvasProps = Omit<StoryMapPage, 'client'> & Pick<ReturnType<typeof useStoryMapViewState>, 'viewMode' | 'toggleViewMode' | 'scoped' | 'toggleScoped' | 'showScenarios' | 'toggleShowScenarios' | 'hugTitles' | 'toggleHugTitles' | 'storyWidth' | 'setStoryWidth'> & {
  client: StoryMapClient;
  theme: ColorMode;
  setTheme: (theme: ColorMode) => void;
  panning: CanvasPanning;
};

type StoryMapToolbarProps = Pick<StoryMapCanvasProps, 'edit' | 'viewMode' | 'toggleViewMode' | 'scoped' | 'toggleScoped' | 'showScenarios' | 'toggleShowScenarios' | 'hugTitles' | 'toggleHugTitles' | 'storyWidth' | 'setStoryWidth' | 'theme' | 'setTheme'> & {
  opened: MapOpened;
  change: MapOpenedChange;
  map: StoryMapClient;
  epics: EpicData[];
  increments: IncrementData[];
};

function StoryMapToolbar({ map, epics, increments, edit, viewMode, toggleViewMode, scoped, toggleScoped, showScenarios, toggleShowScenarios, hugTitles, toggleHugTitles, storyWidth, setStoryWidth, opened, change, theme, setTheme }: StoryMapToolbarProps) {
  // Every epic and sub-epic card, and every story under them.
  const cards = epics.flatMap((epic) => [epic.read_path, ...lanes(epic).map((sub) => sub.read_path)]);
  const stories = epics.flatMap((epic) => storiesShown(epic).map((story) => story.read_path));
  const scenariosShown = useScenariosShown();
  // What Expand All and Collapse All show is the Stories sub-type's (MapOpened.everythingShown, everythingFolded).
  const expandAll = () => change((was) => was.everythingShown(cards, increments, stories));
  const collapseEverything = () => change((was) => was.everythingFolded(epics));
  // Edit Descriptions shows every epic's and sub-epic's description, or hides them all once every one shows.
  const descriptionsShown = opened.allOpen(cards);
  const toggleDescriptions = () => change((was) => (descriptionsShown ? was.closing(cards) : was.opening(cards)));
  return (
    <StoryMapToolbarShown
      file={map.file}
      theme={theme}
      onTheme={setTheme}
      scenarios={{ isOn: showScenarios, onToggle: toggleShowScenarios }}
      scenariosShown={scenariosShown}
      increments={{ isOn: viewMode === 'increment', onToggle: toggleViewMode }}
      ticketScope={map.client.scope.length > 0 ? { isOn: scoped, onToggle: toggleScoped } : null}
      onExpandAll={expandAll}
      onCollapseAll={collapseEverything}
      descriptions={{ isOn: descriptionsShown, onToggle: toggleDescriptions }}
      hugTitles={{ isOn: hugTitles, onToggle: toggleHugTitles }}
      storyWidth={storyWidth}
      narrowest={NARROWEST_STORY_WIDTH}
      onStoryWidth={setStoryWidth}
      formats={<FormatBadgesView map={map} edit={edit} />}
    />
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
// tells the chat and answers the map with that format's badge red, so the page never says they are saved.
function MapSavingView({ map }: { map: StoryMapClient }) {
  const waits = map.client.editsWait;
  const saving = map.saving;
  const framing = useContext(PageFramingContext);
  // Framed as a pane of the guidance page, an edit not saved goes to that page's error icon and is not drawn here.
  const saidOnPanel = framing.isFramed && saving.state === 'failed';
  useEffect(() => {
    if (framing.isFramed && saving.state === 'failed') framing.say(`Not saved in the Story UI: ${saving.reason}`);
  }, [framing, saving]);
  return (
    <div className="status-rail">
      {!(waits && saving.state === 'saved') && !saidOnPanel && <SavingView saving={saving} />}
      {waits && <p className="edit-saving is-saving" role="status" data-testid="edit-waits">waits in the change log: click its format's badge to write it</p>}
    </div>
  );
}

function StoryMapCanvasView(props: StoryMapCanvasProps) {
  const { client, failure, fix, edit, retry, sendToChat, sentToChat, showInChat, catchingUp, dismissFailure, refusedEntries, viewMode, showScenarios, hugTitles, storyWidth, panning } = props;
  const map = useRootShown(client);
  const { shown, naming } = useNodeBeingNamed(map, edit);
  const epics = epicsShown(shown, props.scoped);
  // The whole map, whatever the scope shown, so showing more of it never reads as a node landing in a folded lane.
  const { opened, change } = useMapOpened(map, shown.epics, props.failed);
  const columnWidths = useColumnWidths(opened.folded);
  const scenariosFiles = useMemo(() => scenariosFilesOpened(map, props.followed), [map, props.followed]);
  // The map's sending, lent to every node view on the canvas, and the entry hook it draws each of their edits from.
  const { sending, parts } = useEnteredEdits(client, edit);

  return (
    <main className="story-map-workspace">
      <StoryMapToolbar {...props} map={map} epics={epics} increments={shown.increments} opened={opened} change={change} />
      {failure && <FailureBandView failure={failure} fix={fix} onDismiss={dismissFailure} onRetry={retry} onSendToChat={sendToChat} sentToChat={sentToChat} />}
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
              <StoryHierarchyView map={map} epics={epics} increments={shown.increments} opened={opened} change={change} showScenarios={showScenarios} showIncrements={viewMode === 'increment'} hugTitles={hugTitles} storyWidth={storyWidth} edit={edit} onOpenFile={showInChat} columnWidths={columnWidths} />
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
