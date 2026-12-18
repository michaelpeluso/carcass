// H2: yes rate with P1 or mAL silenced against intact, per partner, at the high cue rate (h2_lesions_m2_da_cva_f1).
import type { MindCell } from '../../types'
import { C, Grid, pct, PROFILE_LABEL, scale, ticks } from './figkit'
import { TipG } from '../Tip'

const FILE = 'h2_lesions_m2_da_cva_f1'
const CONDS: [string, string, string][] = [['baseline', 'intact', C.muted], ['lesion:p1', 'P1 silenced', C.no],
  ['lesion:mal', 'mAL silenced', C.da]]
const PARTNERS = ['virgin_female', 'mated_female', 'male', 'no_cue']

export default function LesionBars({ cells, point = 1 }: { cells: MindCell[]; point?: number }) {
  const L = 40, T = 14, B = 200, y = scale(0, 1, B, T)
  return (
    <svg viewBox="0 0 440 262" role="img" aria-label="Yes rate with P1 or mAL silenced, per partner">
      <Grid x0={L} x1={430} y={y} values={ticks(0, 1, 0.25)} fmt={(v) => `${v * 100}%`} />
      {PARTNERS.map((p, i) => {
        const gx = L + 14 + i * 97
        const [w1, w2] = (PROFILE_LABEL[p] ?? p).split(' ')
        return (
          <g key={p}>
            {CONDS.map(([cond, label, col], j) => {
              const c = cells.find((r) => r.file === FILE && r.point === point && r.condition === cond && r.profile === p)
              if (!c || c.yes == null) return null
              const bx = gx + j * 25
              return (
                <TipG key={cond} data-bar={`${p}:${cond}`} tip={`${PROFILE_LABEL[p] ?? p}, ${label}: ${c.k}/${c.n} = ${pct(c.yes)}`}>
                  <rect x={bx} y={y(c.yes)} width={21} height={Math.max(0.8, B - y(c.yes))} fill={col} opacity={j ? 1 : 0.55} />
                  <line x1={bx + 10.5} x2={bx + 10.5} y1={y(c.ci_low ?? c.yes)} y2={y(c.ci_high ?? c.yes)} stroke={C.text} />
                </TipG>
              )
            })}
            <text x={gx + 36} y={B + 16} textAnchor="middle" className="lab">{w1}</text>
            <text x={gx + 36} y={B + 29} textAnchor="middle" className="sm">{w2 ?? ''}</text>
          </g>
        )
      })}
      {CONDS.map(([, label, col], j) => (
        <g key={label} transform={`translate(${L + 10 + j * 112} ${B + 44})`}>
          <rect width={10} height={10} fill={col} opacity={j ? 1 : 0.55} /><text x={15} y={9} className="sm">{label}</text>
        </g>
      ))}
    </svg>
  )
}
