// H1: all 15 cue mixtures at the high cue rate, laid out by how many cue groups are on; held-out mixtures ringed.
import type { MindCell } from '../../types'
import { C, CUE_LABEL, cuesOf, pct, shortOf } from './figkit'
import { TipG } from '../Tip'

export default function ComboLattice({ cells, test, point = 1 }: { cells: MindCell[]; test: string[]; point?: number }) {
  const combos = cells.filter((c) => c.point === point && c.profile.startsWith('combo:'))
  const levels = [1, 2, 3, 4].map((n) => combos.filter((c) => cuesOf(c.profile).length === n))
  const W = 460, TOP = 26, GAP = 82
  const pos = new Map<string, [number, number]>()
  levels.forEach((row, li) => row.forEach((c, i) => pos.set(c.profile, [30 + (W - 40) * (i + 0.5) / row.length, TOP + li * GAP])))
  const max = Math.max(0.01, ...combos.map((c) => c.yes ?? 0))
  const held = new Set(test)
  const edges: [string, string][] = []
  for (const a of combos) for (const b of combos) {
    const ca = cuesOf(a.profile), cb = cuesOf(b.profile)
    if (cb.length === ca.length + 1 && ca.every((x) => cb.includes(x))) edges.push([a.profile, b.profile])
  }
  return (
    <svg viewBox={`0 0 ${W} 330`} role="img" aria-label="Yes rate for each of the 15 cue mixtures">
      {['1 cue', '2 cues', '3 cues', '4 cues'].map((t, i) => <text key={t} x={0} y={TOP + i * GAP + 4} className="sm">{t}</text>)}
      {edges.map(([a, b]) => {
        const [x1, y1] = pos.get(a)!, [x2, y2] = pos.get(b)!
        return <line key={a + b} x1={x1} y1={y1} x2={x2} y2={y2} stroke={C.line} />
      })}
      {combos.map((c) => {
        const [cx, cy] = pos.get(c.profile)!
        const v = c.yes ?? 0, t = v / max
        return (
          <TipG key={c.profile} data-node={c.profile} tip={`${cuesOf(c.profile).map((x) => CUE_LABEL[x] ?? x).join(' + ')}: ${c.k}/${c.n} = ${pct(v)}` +
              (held.has(c.profile) ? ' (held out)' : '')}>
            {held.has(c.profile) && <circle data-held-out cx={cx} cy={cy} r={22} fill="none" stroke={C.muted} strokeDasharray="3 2" />}
            <circle cx={cx} cy={cy} r={17} fill={C.da} fillOpacity={0.08 + 0.92 * t} stroke={C.panel} strokeWidth={1.5} />
            <text x={cx} y={cy + 4} textAnchor="middle"
              style={{ fontSize: 10.5, fontWeight: 600, fill: t > 0.55 ? C.panel : C.text }}>{shortOf(c.profile)}</text>
            <text x={cx} y={cy + 31} textAnchor="middle" className="sm">{pct(v)}</text>
          </TipG>
        )
      })}
    </svg>
  )
}
