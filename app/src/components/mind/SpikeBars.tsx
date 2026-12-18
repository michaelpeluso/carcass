// H2 inside the hub: P1 spikes per tap for each directional neural check (DEC-045), its two compared cells as bars,
// at the scored point. The check's own outcome is printed beside it.
import type { MindItem } from '../../types'
import { C, scale, ticks, VGrid } from './figkit'
import { TipG } from '../Tip'

const LABEL: Record<string, [string, string, string]> = {          // [a, b, figure]
  'CHK-KALLMAN-2F': ['F cells driven', 'No partner', 'Kallman 2B'],
  'CHK-CLOWNEY-1GI': ['Male', 'Virgin female', 'Clowney 1G-I'],
  'CHK-CLOWNEY-6G': ['cVA-scented female', 'Virgin female', 'Clowney 6G'],
  'CHK-CLOWNEY-5F-MATED': ['Mated, no antennae', 'Mated female', 'Clowney 5F'],
}

export default function SpikeBars({ neural, point = '1' }: { neural: MindItem[]; point?: string }) {
  const rows = neural.filter((it) => LABEL[it.id] && it.points[point])
  const top = Math.max(10, ...rows.flatMap((it) => [it.points[point].a ?? 0, it.points[point].b ?? 0]))
  const xmax = Math.ceil(top / 20) * 20
  const L = 118, R = 300, T = 8, G = 62, x = scale(0, xmax, L, R)
  const H = T + G * rows.length + 30
  return (
    <svg viewBox={`0 0 330 ${H}`} role="img" aria-label="P1 spikes per tap in each neural check">
      <VGrid y0={T} y1={T + G * rows.length - 8} x={x} values={ticks(0, xmax, 20)} fmt={(v) => String(v)} />
      <text x={(L + R) / 2} y={H - 2} textAnchor="middle" className="sm">P1 spikes per tap</text>
      {rows.map((it, i) => {
        const pt = it.points[point], [la, lb, fig] = LABEL[it.id], yy = T + i * G
        const ok = pt.passes === true
        return (
          <TipG key={it.id} data-check={it.id} tip={`${it.id}: ${it.phenotype} (${it.source}); ${la} ${pt.a?.toFixed(1)} vs ${lb} ${pt.b?.toFixed(1)}; ` +
              (ok ? 'pass' : 'not passed')}>
            <text x={L} y={yy + 8} className="sm" style={{ fill: ok ? C.yes : C.no, fontWeight: 600 }}>
              {`${fig} ${ok ? '✓ pass' : '✗ not passed'}`}</text>
            {([[la, pt.a ?? 0, 0], [lb, pt.b ?? 0, 1]] as [string, number, number][]).map(([lab, v, k]) => (
              <g key={k}>
                <text x={L - 8} y={yy + 23 + k * 18} textAnchor="end" className="lab" style={{ fontSize: 11 }}>{lab}</text>
                <rect x={L} y={yy + 13 + k * 18} width={Math.max(1.5, x(v) - L)} height={14} fill={C.da} opacity={k ? 0.45 : 0.9} />
                <text x={x(v) + 5} y={yy + 24 + k * 18} className="sm">{v.toFixed(1)}</text>
              </g>
            ))}
          </TipG>
        )
      })}
    </svg>
  )
}
