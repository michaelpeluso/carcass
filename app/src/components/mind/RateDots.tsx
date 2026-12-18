// H0: yes rate per partner, fitted dopamine state (filled) and wiring alone (hollow), with 95% Wilson intervals.
import type { MindCell } from '../../types'
import { C, pct, PROFILE_LABEL, PROFILES, scale, ticks, VGrid } from './figkit'
import { TipG } from '../Tip'

export default function RateDots({ cells }: { cells: MindCell[] }) {
  const rows = PROFILES.filter((p) => cells.some((c) => c.profile === p))
  const top = Math.max(0.1, ...cells.filter((c) => rows.includes(c.profile)).map((c) => c.ci_high ?? 0))
  const xmax = Math.ceil(top * 10) / 10
  const L = 124, R = 430, T = 12, ROW = 40, x = scale(0, xmax, L, R)
  const H = T + ROW * rows.length + 22
  return (
    <svg viewBox={`0 0 440 ${H}`} role="img" aria-label="Yes rate per tap for each partner, both model states">
      <VGrid y0={T - 4} y1={T + ROW * rows.length - 8} x={x} values={ticks(0, xmax, 0.1)} fmt={(v) => `${Math.round(v * 100)}%`} />
      {rows.map((p, i) => {
        const y = T + i * ROW + 12
        return (
          <g key={p}>
            <text x={L - 10} y={y + 4} textAnchor="end" className="lab">{PROFILE_LABEL[p] ?? p}</text>
            {(['dopamine', 'wiring'] as const).map((state) => {
              const c = cells.find((r) => r.profile === p && r.state === state)
              if (!c || c.yes == null) return null
              const yy = state === 'dopamine' ? y - 3 : y + 9
              const col = state === 'dopamine' ? C.da : C.wire
              return (
                <TipG key={state} data-mark={state} tip={`${PROFILE_LABEL[p] ?? p}, ${state === 'dopamine' ? 'dopamine state' : 'wiring alone'}: ` +
                    `${c.k}/${c.n} = ${pct(c.yes)} (95%: ${pct(c.ci_low ?? 0)}-${pct(c.ci_high ?? 0)})`}>
                  <line x1={x(c.ci_low ?? c.yes)} x2={x(c.ci_high ?? c.yes)} y1={yy} y2={yy} stroke={col} strokeWidth={1.8} />
                  <circle cx={x(c.yes)} cy={yy} r={state === 'dopamine' ? 5 : 4.5} fill={state === 'dopamine' ? col : C.panel}
                    stroke={col} strokeWidth={1.6} />
                </TipG>
              )
            })}
          </g>
        )
      })}
    </svg>
  )
}
