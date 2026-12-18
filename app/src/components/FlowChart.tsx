// The flow chart beside the brain (DEC-047 dashboard, round 9): Sense / Weigh / Decide / Act, the study's documented
// routes between its groups (each edge cites its paper in sources.ts HELP.flow), and leaders from each node to its
// group's real left and right soma centroids in the brain (projected by Brain3D every frame). Sensory groups have no
// soma in the CNS, so their leaders run to the senses card. Nothing here is computed about the model: an edge lights
// when its source group has spiked since touch in this run, and the counts are the run's own group series.
import { useLayoutEffect, useRef, useState, type CSSProperties, type MutableRefObject } from 'react'
import { createPortal } from 'react-dom'
import { CLAIMS, HELP, ROLES, type GroupId } from '../sources'
import { useApp } from '../store'
import { usePalette } from '../theme'
import type { EncounterResult } from '../types'
import PanelHelp from './PanelHelp'

export type Projected = Record<string, { L: [number, number] | null; R: [number, number] | null }>

// Heights as fractions of the chart's own height (round 14: spread down the column; This meeting sits below it).
export const STAGES = [
  { label: '1 · Sense', y: 0.02, groups: ['f_cells_fore', 'm_cells_fore', 'gr32a_grn', 'or67d_orn'] },
  { label: '2 · Weigh', y: 0.405, groups: ['vab3', 'mal'] },
  { label: '3 · Decide', y: 0.635, groups: ['p1'] },
  { label: '4 · Act', y: 0.78, groups: ['song_dn'] },
] as const

const NODE_Y: Record<string, number> = { f_cells_fore: 0.075, m_cells_fore: 0.155, gr32a_grn: 0.235, or67d_orn: 0.315,
  vab3: 0.46, mal: 0.545, p1: 0.69, song_dn: 0.835 }
export const SENSE: GroupId[] = ['f_cells_fore', 'm_cells_fore', 'gr32a_grn', 'or67d_orn']
const NODES = Object.keys(NODE_Y) as GroupId[]

/** kind: excite (arrow), inhibit (T-bar), indirect (dashed arrow); help: the HELP.flow item that cites it. */
export const EDGES: { from: GroupId; to: GroupId; kind: 'excite' | 'inhibit' | 'indirect'; help: string }[] = [
  { from: 'f_cells_fore', to: 'vab3', kind: 'excite', help: 'Female scent → go relay' },
  { from: 'f_cells_fore', to: 'mal', kind: 'excite', help: 'Female scent → brake relay' },
  { from: 'm_cells_fore', to: 'mal', kind: 'excite', help: 'Male scent → brake relay' },
  { from: 'gr32a_grn', to: 'mal', kind: 'excite', help: 'Male mark → brake relay' },
  { from: 'or67d_orn', to: 'p1', kind: 'indirect', help: 'cVA smell ⇢ decision centre' },
  { from: 'vab3', to: 'p1', kind: 'excite', help: 'Go relay → decision centre' },
  { from: 'mal', to: 'p1', kind: 'inhibit', help: 'Brake relay ⊣ decision centre' },
  { from: 'p1', to: 'song_dn', kind: 'excite', help: 'Decision centre → song command' },
]

/** True when the group spiked in any frame from touch up to and including `frame`. */
export function firedSinceTouch(result: EncounterResult | null, group: string, frame: number): boolean {
  const s = result?.groups[group]
  if (!s || frame < result.pre_frames) return false
  for (let f = result.pre_frames; f <= Math.min(frame, s.length - 1); f++) if (s[f] > 0) return true
  return false
}

/** True when the group spiked in this frame or the two before it (the node is drawn bold). */
export function firingNow(result: EncounterResult | null, group: string, frame: number): boolean {
  const s = result?.groups[group]
  if (!s || frame < result.pre_frames) return false
  return (s[frame] ?? 0) + (s[frame - 1] ?? 0) + (s[frame - 2] ?? 0) > 0
}

function luminance(hex: string): number {
  const n = parseInt(hex.slice(1), 16)
  return (0.2126 * (n >> 16) + 0.7152 * ((n >> 8) & 255) + 0.0722 * (n & 255)) / 255
}

interface Tip { x: number; y: number; title: string; text: string; source: string }

/** A tip's fixed place beside the pointer, kept inside the window (above the pointer near the window's foot). */
export function tipPlace(tip: { x: number; y: number }): CSSProperties {
  const vw = typeof window === 'undefined' ? 1280 : window.innerWidth
  const vh = typeof window === 'undefined' ? 800 : window.innerHeight
  const left = Math.max(8, Math.min(tip.x + 12, vw - 262))
  return tip.y > vh - 160 ? { position: 'fixed', left, bottom: vh - tip.y + 12 } : { position: 'fixed', left, top: tip.y + 12 }
}

export default function FlowChart({ result, frame, projected, leaderSink, width, height, chartX, sensesAnchor, eyeAnchor,
  counts, tight = false }: {
  result: EncounterResult | null; frame: number; projected: Projected | null; width: number; height: number
  leaderSink?: MutableRefObject<((p: Projected) => void) | null>   // set here: redraws the leaders without a render
  chartX: number; sensesAnchor: [number, number] | null; eyeAnchor?: [number, number] | null
  counts?: Record<string, { total: number; placed: number }>; tight?: boolean   // tight: one cell-type line per node
}) {
  const palette = usePalette()
  const literature = useApp((s) => s.literature)
  const [tip, setTip] = useState<Tip | null>(null)
  const y = (g: string) => NODE_Y[g] * height
  const nodeX = chartX + 26
  const col = (g: string) => palette.groups[g] ?? palette.edge
  const overImaging = (g: string) => (luminance(col(g)) < 0.25 ? palette.edge : col(g))   // ink would vanish on the inset
  const short = (label: string) => {
    const item = HELP.flow.items.find((it) => it.label === label)
    return (item?.refs ?? []).map((r) => ('paper' in r ? literature[r.paper]?.short ?? r.paper : '')).filter(Boolean)
      .join('; ')
  }
  const claimSource = (id: string | null) => {
    const paper = CLAIMS.find((c) => c.id === id)?.paper
    return paper ? literature[paper]?.short ?? paper : ''
  }
  const leaderD = (g: string, [ax, ay]: [number, number]) => {
    const mx = (nodeX + ax) / 2
    return `M${nodeX - 10} ${y(g)} C ${mx} ${y(g)}, ${mx + 30} ${ay}, ${ax} ${ay}`
  }
  const svg = useRef<SVGSVGElement>(null)
  const geom = useRef(leaderD)
  geom.current = leaderD
  useLayoutEffect(() => {
    if (!leaderSink) return
    leaderSink.current = (p) => {
      for (const el of svg.current?.querySelectorAll<SVGGElement>('g.leader[data-side]:not(.eye-leader)') ?? []) {
        const pt = p[el.dataset.group!]?.[el.dataset.side as 'L' | 'R']
        if (!pt) continue
        el.querySelector('path')?.setAttribute('d', geom.current(el.dataset.group!, pt))
        const c = el.querySelector('circle')
        c?.setAttribute('cx', String(pt[0]))
        c?.setAttribute('cy', String(pt[1]))
      }
    }
    return () => { leaderSink.current = null }
  }, [leaderSink])
  const show = (e: React.MouseEvent, title: string, text: string, source: string) =>
    setTip({ x: e.clientX, y: e.clientY, title, text, source })

  return (
    <div className={`flow-layer${tight ? ' tight' : ''}`} style={{ width, height }} onMouseLeave={() => setTip(null)}>
      <svg className="flow-svg" ref={svg} width={width} height={height} aria-label="flow chart">
        <defs>
          {/* round 14: markers in fixed pixels (userSpaceOnUse), so a lit, thicker edge keeps the same head on its end */}
          <marker id="fc-arrow" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="8" markerHeight="8"
            markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="context-stroke" /></marker>
          <marker id="fc-tbar" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="10" markerHeight="10"
            markerUnits="userSpaceOnUse" orient="auto">
            <path d="M5 0 L5 10" stroke={palette.inhibit} strokeWidth="2.4" /></marker>
        </defs>
        {NODES.map((g) => {
          const on = firedSinceTouch(result, g, frame)
          if (SENSE.includes(g)) {
            if (!sensesAnchor) return null
            const [ex, ey] = sensesAnchor
            return <path key={`lead-${g}`} className="leader" data-group={g}
              d={`M${nodeX - 10} ${y(g)} C ${nodeX - 120} ${y(g)}, ${ex + 120} ${ey}, ${ex} ${ey}`} fill="none"
              stroke={on ? col(g) : palette.edge} strokeOpacity={on ? 0.7 : 0.18} strokeWidth={on ? 1.3 : 1} />
          }
          const p = projected?.[g]
          return (['L', 'R'] as const).map((side) => {
            const pt = p?.[side]
            if (!pt) return null
            const [ax, ay] = pt
            return (
              <g key={`lead-${g}-${side}`} className="leader" data-group={g} data-side={side}>
                <path d={leaderD(g, pt)} fill="none"
                  stroke={overImaging(g)} strokeOpacity={on ? 0.85 : 0.25} strokeWidth={on ? 1.5 : 1} />
                <circle cx={ax} cy={ay} r={on ? 8 : 5} fill="none" stroke={overImaging(g)}
                  strokeOpacity={on ? 1 : 0.5} strokeWidth="1.3" />
              </g>
            )
          })
        })}
        {eyeAnchor && (['L', 'R'] as const).map((side) => {
          const pt = projected?.lc10a?.[side]
          if (!pt) return null
          const [ex, ey] = eyeAnchor
          return (
            <g key={`eye-${side}`} className="leader eye-leader" data-group="lc10a" data-side={side}>
              <path d={`M${ex} ${ey} L${ex + 16} ${ey} L${pt[0]} ${pt[1]}`} fill="none" stroke={col('lc10a')} strokeOpacity={0.4} />
              <circle cx={pt[0]} cy={pt[1]} r={4} fill="none" stroke={col('lc10a')} strokeOpacity={0.75} />
            </g>
          )
        })}
        {EDGES.map((e) => {
          const on = firedSinceTouch(result, e.from, frame)
          const a = y(e.from)          // edges leave and reach each node's dot, which sits on its y (round 14)
          const b = y(e.to)
          const bulge = 24 + Math.abs(b - a) * 0.14
          const d = `M${nodeX - 15} ${a} C ${nodeX - bulge} ${a}, ${nodeX - bulge} ${b}, ${nodeX - 15} ${b}`
          const stroke = e.kind === 'inhibit' ? palette.inhibit : on ? col(e.from) : palette.edge
          const dash = e.kind === 'indirect' ? '1 4' : on ? '6 4' : undefined
          const help = HELP.flow.items.find((it) => it.label === e.help)
          return (
            <g key={`${e.from}-${e.to}`} className="edge" data-edge={`${e.from}-${e.to}`} data-kind={e.kind}
              data-active={on ? 'yes' : 'no'}>
              <path d={d} fill="none" stroke={stroke} strokeOpacity={on ? 0.95 : 0.45} strokeWidth={on ? 2 : 1.2}
                strokeDasharray={dash} className={on && e.kind !== 'indirect' ? 'flowing' : undefined}
                markerEnd={`url(#${e.kind === 'inhibit' ? 'fc-tbar' : 'fc-arrow'})`} />
              <path d={d} fill="none" stroke="transparent" strokeWidth="10" className="edge-hit"
                onMouseMove={(ev) => show(ev, e.help, help?.plain ?? '', short(e.help))} />
            </g>
          )
        })}
      </svg>
      <div className="flow-col" style={{ left: chartX }}>
        {STAGES.map((s, i) => (
          <div key={s.label} className={`fhead${s.groups.some((g) => firingNow(result, g, frame)) ? ' on' : ''}`}
            style={{ top: s.y * height }}>{s.label}{i === 0 && <span className="flow-help"><PanelHelp panel="flow" /></span>}</div>
        ))}
        {NODES.map((g) => {
          const on = firedSinceTouch(result, g, frame)
          const now = firingNow(result, g, frame)
          const r = ROLES[g]
          const c = counts?.[g]
          const v = result?.groups[g]?.[frame] ?? 0
          return (
            <div key={g} className={`fnode${now ? ' live' : ''}${result && frame >= result.pre_frames && !on ? ' off' : ''}`}
              style={{ top: y(g) }} data-group={g}
              onMouseMove={(e) => setTip({ x: e.currentTarget.getBoundingClientRect().left,
                y: e.currentTarget.getBoundingClientRect().bottom - 6, title: `${r.plain} · ${r.sci}`,
                text: r.sentence || r.sci, source: claimSource(r.claim) })}
              onMouseLeave={() => setTip(null)}>
              <span className="fdot" style={{ background: col(g), opacity: on ? 1 : 0.45 }} />
              <span className="nm">{r.plain}</span>
              <span className="ct" style={{ color: col(g), visibility: result ? 'visible' : 'hidden' }}>{v}</span>
              <span className="sc">{r.sci}{c ? ` · ${c.total} cells${c.placed < c.total ? ` (${c.placed} placed)` : ''}` : ''}</span>
            </div>
          )
        })}
      </div>
      {tip && (
        // round 14: drawn in the page body at window coordinates, so the This meeting card (and any plate) never
        // covers it; near the window's foot it opens above the pointer
        createPortal(<div className="flow-tip" role="tooltip" style={tipPlace(tip)}>
          <b>{tip.title}</b><div>{tip.text}</div>{tip.source && <div className="muted">{tip.source}</div>}
        </div>, document.body)
      )}
    </div>
  )
}
