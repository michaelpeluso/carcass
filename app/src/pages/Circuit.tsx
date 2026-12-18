// The Circuit map page (DEC-047 ladder; 2026-11-29 "the courtship circuit"): the study's cell groups from sense to
// song, the documented routes between them (the dashboard flow chart's EDGES, each citing its paper in HELP.flow),
// each group's cell count from the server's layout, and the Phase 0.3 reachability table (GET /api/reachability).
// Nothing is computed about the model here; the page lays out what the server and sources.ts already hold.
import { useEffect, useState } from 'react'
import * as api from '../api'
import { EDGES, STAGES } from '../components/FlowChart'
import { Cite, CiteText } from '../components/Cite'
import { PageHead, Rail, Sec, useActiveSection } from '../components/Page'
import { Glossed } from '../components/Term'
import { HoverTip } from '../components/Tip'
import { HELP, ROLES, type GroupId } from '../sources'
import { usePalette, useTheme } from '../theme'
import type { Layout, Reachability } from '../types'

const COL_X = [20, 255, 490, 725]          // left edge of each stage's column (viewBox 900 x 420)
const NODE_W = 160, NODE_H = 58
const STAGE_Y: Record<string, number[]> = {   // node centres, top to bottom, per stage
  '1 · Sense': [62, 152, 242, 332], '2 · Weigh': [107, 287], '3 · Decide': [197], '4 · Act': [197],
}

/** One plain line under each stage heading in the cell groups section; no claim beyond the diagram's cited routes. */
export const STAGE_INTRO: Record<string, string> = {
  '1 · Sense': 'Taste cells on the forelegs and smell cells on the antennae pick up the partner’s pheromones.',
  '2 · Weigh': 'Two relays carry those signals inward, one exciting the decision centre and one holding it back.',
  '3 · Decide': 'The decision centre weighs the go against the brake.',
  '4 · Act': 'Its output drives the song command neurons, and their firing is the yes.',
}

const SECS: [string, string][] = [['c-diagram', 'Circuit diagram'], ['c-groups', 'Cell groups'],
  ['c-vision', 'Visual pathway'], ['c-reach', 'Reachability before simulation']]

/** Where each group's box sits: column by stage, row by its order in the stage. */
export function nodeBoxes(): Record<string, { x: number; y: number }> {
  const out: Record<string, { x: number; y: number }> = {}
  STAGES.forEach((st, c) => st.groups.forEach((g, r) => { out[g] = { x: COL_X[c], y: STAGE_Y[st.label][r] - NODE_H / 2 } }))
  return out
}

function edgePath(a: { x: number; y: number }, b: { x: number; y: number }): string {
  const x1 = a.x + NODE_W, y1 = a.y + NODE_H / 2, x2 = b.x - 6, y2 = b.y + NODE_H / 2
  const mx = (x1 + x2) / 2
  return `M${x1},${y1} C${mx},${y1} ${mx},${y2} ${x2},${y2}`
}

export default function Circuit({ layout }: { layout: Layout | null }) {
  const palette = usePalette()
  const theme = useTheme((s) => s.id)
  const [reach, setReach] = useState<Reachability | null>(null)
  const [edgeSet, setEdgeSet] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  useEffect(() => {
    api.getReachability().then((r) => { setReach(r); setEdgeSet(r.rows[0]?.edges ?? null) }).catch((e) => setError(String(e)))
  }, [])
  const active = useActiveSection('.sec')
  const boxes = nodeBoxes()
  const flow = HELP.flow.items
  const sets = reach ? [...new Set(reach.rows.map((r) => r.edges))] : []
  return (
    <div className="page circuit">
      <Rail label="Contents" active={active} items={SECS.map(([id, title], i) => ({ id, k: String(i + 1), title }))} />
      <main><Glossed>
      <PageHead kicker="Circuit" title="The courtship circuit from sense to song" summary={<p>This map presents the cell groups examined in this study, beginning with the sensory neurons on the legs and
        antennae and ending with the neurons that initiate song. Each line represents a pathway identified by a published
        experiment, and hovering over a line shows its source. The model contains every other neuron as well, but these
        groups serve as the points through which it is analysed.</p>} />
      <Sec id="c-diagram" n="1" title={SECS[0][1]}>
      <svg viewBox="0 0 900 420" className="circuit-svg" role="img" aria-label="courtship circuit from senses to song">
        <defs>
          <marker id="c-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">
            <path d="M0,0 L10,5 L0,10 z" fill="var(--muted)" /></marker>
          <marker id="c-bar" viewBox="0 0 4 12" refX="2" refY="6" markerWidth="4" markerHeight="10" orient="auto">
            <rect width="3" height="12" fill={palette.inhibit} /></marker>
        </defs>
        {STAGES.map((st, c) => (
          <text key={st.label} x={COL_X[c]} y={18} className="c-stage">{st.label.toUpperCase()}</text>
        ))}
        {EDGES.map((e) => {
          const item = flow.find((f) => f.label === e.help)
          return (
            <HoverTip key={`${e.from}-${e.to}`} tip={`${e.help}: ${item?.plain ?? ''}`}>
            <path d={edgePath(boxes[e.from], boxes[e.to])} fill="none" data-edge={`${e.from}-${e.to}`}
              stroke={e.kind === 'inhibit' ? palette.inhibit : 'var(--muted)'} strokeWidth={1.8}
              strokeDasharray={e.kind === 'indirect' ? '5 4' : undefined}
              markerEnd={e.kind === 'inhibit' ? 'url(#c-bar)' : 'url(#c-arrow)'} /></HoverTip>
          )
        })}
        {Object.entries(boxes).map(([g, b]) => {
          const role = ROLES[g as GroupId]
          const n = layout?.groups[g]?.length
          return (
            <g key={g} data-node={g} transform={`translate(${b.x},${b.y})`}>
              <rect width={NODE_W} height={NODE_H} rx={8} fill="var(--panel)" stroke="var(--line)" />
              <rect width={4} height={NODE_H} rx={2} fill={palette.groups[g] ?? 'var(--muted)'} />
              <text x={12} y={20} className="c-name">{role.plain}</text>
              <text x={12} y={36} className="c-sci">{role.sci}</text>
              <text x={12} y={50} className="c-sci">{n === undefined ? '' : `${n} cells in the model`}</text>
            </g>
          )
        })}
      </svg>
      <div className="small muted c-legend">→ excites · ⊣ inhibits · dashed lines are indirect and pass through several relays</div>
      </Sec>

      <Sec id="c-groups" n="2" title={SECS[1][1]}>
        {STAGES.map((st, i) => (
          <div key={st.label} className="c-stage">
            <h3>{st.label}</h3>
            <p className="small muted">{STAGE_INTRO[st.label]}</p>
            <div className="c-stage-row">
              <div>
                {st.groups.map((g) => {
                  const role = ROLES[g as GroupId]
                  const routes = flow.filter((f) => EDGES.some((e) => e.help === f.label && e.from === g))
                  return (
                    <div key={g} className="c-group" style={{ borderLeftColor: palette.groups[g] }}>
                      <b>{role.plain}</b> <span className="muted small">{role.sci}</span>
                      {role.sentence && <p className="small"><CiteText text={role.sentence} /></p>}
                      {routes.map((r) => <p key={r.label} className="small"><b>{r.label}.</b> <CiteText text={r.plain} /></p>)}
                    </div>
                  )
                })}
              </div>
              <img className="c-stage-img" width={160} src={`/circuit/stage-${i + 1}-${theme}.png`}
                alt={`The male fly's central nervous system in grey, with the ${st.groups.map((g) => ROLES[g as GroupId].plain.toLowerCase()).join(', ')} in colour`} />
            </div>
          </div>
        ))}
      </Sec>

      <Sec id="c-vision" n="3" title={SECS[2][1]}>
      <p className="small">
        Moving-target visual neurons (<b>{ROLES.lc10a.sci}</b>) enable males to track a partner during courtship{' '}
        <Cite paper="ribeiro2018" />. In the model, however, a moving dot also drives looming-sensitive visual neurons
        (<b>{ROLES.lplc2.sci}</b>), which inhibit pIP10 through PVLP069 and AVLP710m and therefore reduce song. Real
        LPLC2 neurons do not respond to small moving objects <Cite paper="stadele2020" />, which indicates that this
        pathway is an error of the model rather than a property of the fly.
      </p>
      </Sec>

      <Sec id="c-reach" n="4" title={SECS[3][1]}>
      <p className="small muted">
        Before any simulation was run (Phase 0.3), this analysis measured the share of each target’s input that comes
        from each cue group within{reach ? ` ${reach.hops}` : ''} synapse hops and ranked it against{' '}
        {reach ? reach.n_null : '…'} random sensory groups of the same size, where a rank of 100 places the cue group
        above all of them. The signed share subtracts inhibitory from excitatory input under the model’s baseline signs.
      </p>
      {error && <p className="small no">Could not load: {error}</p>}
      {reach && <>
        <div className="seg-row">{sets.map((s) => (
          <button key={s} type="button" className={`chip${s === edgeSet ? ' on' : ''}`} onClick={() => setEdgeSet(s)}>{s}</button>
        ))}</div>
        <table className="lim-table"><tbody>
          <tr><th>Cue group</th><th>Target</th><th>Input share</th><th>Signed</th><th>Rank vs random</th></tr>
          {reach.rows.filter((r) => r.edges === edgeSet).map((r) => (
            <tr key={`${r.source}-${r.target}`}>
              <td>{r.source}</td><td>{r.target}</td>
              <td className="mono">{(100 * r.input_fraction).toFixed(2)}%</td>
              <td className="mono">{(100 * r.signed).toFixed(2)}%</td>
              <td className="mono">{r.percentile.toFixed(0)}</td>
            </tr>
          ))}
        </tbody></table>
        <p className="small muted">The values are read from results/c0/reachability.json, produced by
          scripts/c0/reachability.py.</p>
      </>}
      </Sec>
      </Glossed></main>
    </div>
  )
}
