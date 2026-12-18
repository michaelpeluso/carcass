// H0 held-out test: each item's intact rate (b) against the rate with a sense removed (a), at the scored point.
// In flies every one of these rises; the label under each pair is the item's own outcome.
import type { MindItem } from '../../types'
import { C, Grid, pct, scale, ticks } from './figkit'
import { TipG } from '../Tip'

const LABEL: Record<string, [string, string]> = {
  'TEST-OR67D-MALE': ['Or67d lost', 'partner: male'],
  'TEST-GR32A-MALE': ['Gr32a lost', 'partner: male'],
  'TEST-GR32A-MATED': ['Gr32a lost', 'partner: mated'],
}

export default function HeldOutPairs({ items }: { items: MindItem[] }) {
  const pts = items.map((it) => {
    const [key, pt] = Object.entries(it.points)[0] ?? ['', {}]
    return { it, key, a: pt.a ?? 0, b: pt.b ?? 0, p: pt.p }
  })
  const ymax = Math.max(0.04, ...pts.flatMap((q) => [q.a, q.b])) * 1.25
  const T = 22, B = 196, y = scale(0, ymax, B, T), step = ymax > 0.2 ? 0.1 : 0.04
  return (
    <svg viewBox="0 0 330 250" role="img" aria-label="Held-out test: courtship before and after removing a sense">
      <Grid x0={40} x1={320} y={y} values={ticks(0, ymax, step)} fmt={(v) => `${Math.round(v * 100)}%`} />
      <text x={40} y={12} className="sm">intact → sense removed (flies: rises)</text>
      {pts.map(({ it, key, a, b, p }, i) => {
        const cx = 80 + i * 92, x0 = cx - 22, x1 = cx + 22
        const [l1, l2] = LABEL[it.id] ?? [it.id, '']
        const failed = it.passes === false
        return (
          <TipG key={it.id} tip={`${it.id} (point ${key}): intact ${pct(b)}, removed ${pct(a)}; p = ${p?.toPrecision(2)}. ${it.phenotype} (${it.source})`}>
            <line x1={x0} x2={x1} y1={y(b)} y2={y(a)} stroke={failed ? C.no : C.yes} strokeWidth={2} />
            <circle cx={x0} cy={y(b)} r={4.5} fill={C.muted} />
            <circle cx={x1} cy={y(a)} r={5} fill={failed ? C.no : C.yes} />
            <text x={cx} y={B + 18} textAnchor="middle" className="lab">{l1}</text>
            <text x={cx} y={B + 32} textAnchor="middle" className="sm">{l2}</text>
            <text x={cx} y={B + 46} textAnchor="middle" className="sm" style={{ fill: failed ? C.no : C.yes, fontWeight: 600 }}>
              {failed ? 'fail' : 'pass'}</text>
          </TipG>
        )
      })}
    </svg>
  )
}
