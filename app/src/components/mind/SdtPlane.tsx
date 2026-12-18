// H5: change in criterion c against change in sensitivity d' with 90% bootstrap intervals, at the high cue rate.
// The square is "unchanged" (+/- analysis.smallest_change_z). Filled marks are scored in the fitted dopamine state;
// the hollow mark is the wiring alone with mAL inhibition removed (descriptive). Saturated points are not drawn.
import type { DecisionSet, SdtTerm } from '../../types'
import { C, scale, ticks } from './figkit'
import { TipG } from '../Tip'

interface Mark { label: string; c: SdtTerm; d: SdtTerm; col: string; filled: boolean }

function mark(set: DecisionSet, key: 'dopamine' | 'octopamine', label: string, col: string, filled: boolean): Mark | null {
  const pt = set[key]?.points?.['1']
  if (!pt?.sdt || pt.saturated) return null
  return { label, c: pt.sdt.c, d: pt.sdt.d, col, filled }
}

export default function SdtPlane({ dopamine_state, wiring, smallest, gain }: { dopamine_state: DecisionSet;
  wiring: DecisionSet; smallest: number; gain: number }) {
  const marks = [mark(dopamine_state, 'dopamine', `Dopamine state, g ${gain} → 0`, C.da, true),
    mark(dopamine_state, 'octopamine', 'Octopamine loss', C.muted, true),
    mark(wiring, 'dopamine', 'Wiring alone, g 1 → 0', C.wire, false)].filter((m): m is Mark => m !== null)
  const lo = (k: 'c' | 'd') => Math.min(-1, ...marks.map((m) => m[k].ci[0]))
  const hi = (k: 'c' | 'd') => Math.max(1, ...marks.map((m) => m[k].ci[1]))
  const cx0 = Math.floor(lo('c') * 2) / 2, cx1 = Math.ceil(hi('c') * 2) / 2
  const dy0 = Math.floor(lo('d') * 2) / 2, dy1 = Math.ceil(hi('d') * 2) / 2
  const L = 70, R = 520, T = 14, B = 300, x = scale(cx0, cx1, L, R), y = scale(dy0, dy1, B, T)
  const sgn = (v: number) => (v > 0 ? `+${v}` : String(v))
  return (
    <svg viewBox="0 0 760 340" role="img" aria-label="Change in criterion and sensitivity for each state">
      <rect data-unchanged data-from={-smallest} data-to={smallest} x={x(-smallest)} y={y(smallest)}
        width={x(smallest) - x(-smallest)} height={y(-smallest) - y(smallest)} fill={C.panel2} />
      <text x={x(smallest) - 4} y={y(smallest) + 14} textAnchor="end" className="sm">unchanged</text>
      {ticks(cx0, cx1, 0.5).map((v) => (
        <g key={`c${v}`}>
          <line x1={x(v)} x2={x(v)} y1={T} y2={B} stroke={C.line} strokeDasharray={v ? '2 3' : undefined} />
          <text x={x(v)} y={B + 14} textAnchor="middle" className="tk">{sgn(v)}</text>
        </g>
      ))}
      {ticks(dy0, dy1, 0.5).map((v) => (
        <g key={`d${v}`}>
          <line x1={L} x2={R} y1={y(v)} y2={y(v)} stroke={C.line} strokeDasharray={v ? '2 3' : undefined} />
          <text x={L - 6} y={y(v) + 3} textAnchor="end" className="tk">{sgn(v)}</text>
        </g>
      ))}
      <text x={(L + R) / 2} y={B + 32} textAnchor="middle" className="lab">change in criterion c (z); left = more willing</text>
      <text x={16} y={(T + B) / 2} textAnchor="middle" className="lab" transform={`rotate(-90 16 ${(T + B) / 2})`}>
        change in sensitivity d′ (z)</text>
      {marks.map((m) => (
        <TipG key={m.label} data-sdt={m.label} tip={`${m.label}: Δc ${m.c.change.toFixed(2)} [${m.c.ci.map((v) => v.toFixed(2)).join(', ')}] ${m.c.verdict}; ` +
            `Δd′ ${m.d.change.toFixed(2)} [${m.d.ci.map((v) => v.toFixed(2)).join(', ')}] ${m.d.verdict}`}>
          <line x1={x(m.c.ci[0])} x2={x(m.c.ci[1])} y1={y(m.d.change)} y2={y(m.d.change)} stroke={m.col} strokeWidth={1.6} />
          <line x1={x(m.c.change)} x2={x(m.c.change)} y1={y(m.d.ci[0])} y2={y(m.d.ci[1])} stroke={m.col} strokeWidth={1.6} />
          <circle cx={x(m.c.change)} cy={y(m.d.change)} r={6} fill={m.filled ? m.col : C.panel} stroke={m.col} strokeWidth={2} />
        </TipG>
      ))}
      <g transform="translate(540 24)">
        <text className="lab" style={{ fontWeight: 600 }}>Where each account lands</text>
        <text y={24} className="sm">Willingness: left, d′ on 0</text>
        <text y={42} className="sm">Discrimination: up or down</text>
        {marks.map((m, i) => (
          <g key={m.label} transform={`translate(0 ${74 + i * 22})`}>
            <circle cx={6} cy={-4} r={5} fill={m.filled ? m.col : C.panel} stroke={m.col} strokeWidth={2} />
            <text x={18} y={0} className="sm">{m.label}{m.filled ? '' : ' (descriptive)'}</text>
          </g>
        ))}
      </g>
    </svg>
  )
}
