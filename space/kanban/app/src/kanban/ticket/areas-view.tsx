import type { FormEvent } from 'react'

import type { AreaNodeData } from '../../../../../session/web/generated/session'

import { useBoard } from '../shared/board-context'
import type { FindingNode, ShownAreas } from '../shared/board-store'

// What each area is to a person, by the key the session gives it.
const AREAS: Record<string, { name: string; hint: string }> = {
  primary_area_of_change: { name: 'Primary area of change', hint: 'What this ticket adds or changes' },
  areas_impacted: { name: 'Areas impacted', hint: 'What uses it, so may change a little and is tested again' },
  areas_depended_on: { name: 'Areas depended on', hint: 'What it uses' },
}

const nameOf = (area: string): string => AREAS[area]?.name ?? area

// The three areas of the dialog's ticket, primary area of change first, each with its nodes.
export function AreasView({ areas }: { areas: ShownAreas | null }) {
  if (!areas) return <p className="area-note">Reading the areas…</p>
  return (
    <div className="areas">
      {Object.entries(areas.nodes).map(([area, nodes]) => (
        <AreaView key={area} area={area} nodes={nodes} areNamesRead={areas.areNamesRead} finding={areas.finding?.area === area ? areas.finding : null} />
      ))}
    </div>
  )
}

function AreaView({ area, nodes, areNamesRead, finding }: { area: string; nodes: AreaNodeData[]; areNamesRead: boolean; finding: FindingNode | null }) {
  const { page } = useBoard()
  const name = nameOf(area)
  return (
    <section className="area" aria-label={name}>
      <div className="area-head">
        <span className="area-name">{name}</span>
        <span className="area-note">{AREAS[area]?.hint}</span>
        {finding ? null : (
          <button className="action small" type="button" aria-label={`Add to ${name}`} onClick={() => page.areas.startFinding(area)}>
            Add
          </button>
        )}
      </div>
      {nodes.length ? (
        <ul className="area-nodes">
          {nodes.map(node => (
            <li key={`${node.practice}:${node.path}`} className="area-node">
              <NodeView node={node} unnamed={areNamesRead ? 'no longer in the graph' : 'reading its name…'} />
              <button className="action small" type="button" aria-label={`Take ${node.name || node.path} out of ${name}`} onClick={() => void page.areas.takeOut(area, node)}>
                Take out
              </button>
            </li>
          ))}
        </ul>
      ) : (
        <p className="area-note">Nothing yet.</p>
      )}
      {finding ? <NodeFinderView finding={finding} /> : null}
    </section>
  )
}

// A node as a person reads it: its name and kind, with its path under them, on its practice's colour.
function NodeView({ node, unnamed }: { node: AreaNodeData; unnamed: string }) {
  const { page } = useBoard()
  const practice = page.board.practiceNamed(node.practice)
  return (
    <span className="node-shown" style={{ borderLeftColor: practice?.color }} title={practice?.name ?? node.practice}>
      <span className="node-name">{node.name || <span className="area-note">{unnamed}</span>}</span>
      {node.kind ? <span className="area-note">{node.kind}</span> : null}
      <span className="node-path">{node.path}</span>
    </span>
  )
}

// Looks for a node of the whole graph by part of its name or its path, each found one a press away from the area.
function NodeFinderView({ finding }: { finding: FindingNode }) {
  const { page } = useBoard()
  const submitted = (event: FormEvent) => {
    event.preventDefault()
    void page.areas.find()
  }
  return (
    <form className="node-finder" onSubmit={submitted}>
      <div className="node-finder-line">
        <input aria-label={`Find a node for ${nameOf(finding.area)}`} placeholder="Part of a name, such as show receipt, or a whole path" autoFocus value={finding.text} onChange={event => page.areas.type(event.target.value)} />
        <button className="action small" type="submit" disabled={finding.isLooking || !finding.text.trim()}>
          {finding.isLooking ? 'Looking…' : 'Find'}
        </button>
        <button className="action small" type="button" onClick={() => page.areas.stopFinding()}>
          Close
        </button>
      </div>
      {finding.found ? <FoundNodesView area={finding.area} found={finding.found} /> : null}
    </form>
  )
}

function FoundNodesView({ area, found }: { area: string; found: AreaNodeData[] }) {
  const { page } = useBoard()
  if (!found.length) return <p className="area-note">No other node has that in its name.</p>
  return (
    <ul className="area-nodes found-nodes" aria-label="Nodes found">
      {found.map(node => (
        <li key={`${node.practice}:${node.path}`} className="area-node">
          <NodeView node={node} unnamed="" />
          <button className="action small" type="button" aria-label={`Add ${node.name} to ${nameOf(area)}`} onClick={() => void page.areas.add(area, node)}>
            Add
          </button>
        </li>
      ))}
    </ul>
  )
}
