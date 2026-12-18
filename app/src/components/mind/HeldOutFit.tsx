// H1: the five held-out mixtures, observed (with 95% interval) against each rule's prediction. Both rules were fitted
// on the ten one- and two-cue mixtures (checks.json, reserved_f1 h1); the server gives each prediction (fit.predicted,
// ISS-031): additive = Phi(intercept + the weights of the cues present); pass/fail = p_pass if every required cue is
// present and no vetoing cue is, else p_fail.
import type { MindCell, RuleFit } from '../../types'
import { C, pct, scale, shortOf, ticks, VGrid } from './figkit'
import { HoverTip, TipG } from '../Tip'

export default function HeldOutFit({ cells, test, fit, point = 1 }: { cells: MindCell[]; test: string[]; fit: RuleFit;
  point?: number }) {
  const rows = test.map((t) => ({ t, c: cells.find((r) => r.point === point && r.profile === t) }))
  const top = Math.max(0.1, ...rows.flatMap(({ t, c }) => [c?.ci_high ?? 0, fit.predicted[t].additive, fit.predicted[t].veto]))
  const xmax = Math.ceil(top * 4) / 4
  const L = 60, R = 280, ROW = 46, x = scale(0, xmax, L, R), y0 = 30
  const H = y0 + ROW * rows.length + 46
  return (
    <svg viewBox={`0 0 300 ${H}`} role="img" aria-label="Held-out mixtures: observed against each rule's prediction">
      <VGrid y0={14} y1={y0 + ROW * rows.length - 20} x={x} values={ticks(0, xmax, 0.25)} fmt={(v) => `${v * 100}%`} />
      {rows.map(({ t, c }, i) => {
        const yy = y0 + i * ROW, { additive: a, veto: v } = fit.predicted[t]
        return (
          <g key={t}>
            <text x={L - 8} y={yy + 4} textAnchor="end" className="lab" style={{ fontWeight: 600 }}>{shortOf(t)}</text>
            {c && c.yes != null && (
              <TipG tip={`observed ${c.k}/${c.n} = ${pct(c.yes)}`}>
                <line x1={x(c.ci_low ?? c.yes)} x2={x(c.ci_high ?? c.yes)} y1={yy} y2={yy} stroke={C.text} />
                <circle cx={x(c.yes)} cy={yy} r={4.5} fill={C.text} />
              </TipG>
            )}
            <HoverTip tip={`additive predicts ${pct(a)}`}><path data-combo={t} data-rule="additive" data-value={a} d={`M${x(a)} ${yy - 12} l0 8`} stroke={C.da} strokeWidth={3} /></HoverTip>
            <HoverTip tip={`pass/fail predicts ${pct(v)}`}><path data-combo={t} data-rule="veto" data-value={v} d={`M${x(v)} ${yy + 4} l0 8`} stroke={C.wire} strokeWidth={3} /></HoverTip>
          </g>
        )
      })}
      <g transform={`translate(${L} ${H - 18})`}>
        <rect width={12} height={3} fill={C.da} /><text x={16} y={4} className="sm">{`additive ${fit.additive.held_out_loglik.toFixed(2)}`}</text>
        <rect x={110} width={12} height={3} fill={C.wire} /><text x={126} y={4} className="sm">{`pass/fail ${fit.veto.held_out_loglik.toFixed(2)}`}</text>
      </g>
    </svg>
  )
}
