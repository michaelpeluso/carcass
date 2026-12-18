// H5 visual extension (DEC-046), fitted dopamine state, scored: virgin-female yes rate with the moving dot against
// the empty scene at both cue rates (TEST-VIS-INIT), and whether arousal enlarges the dot's effect (TEST-VIS-GAIN).
import type { VisionTest } from '../../types'
import { C, Grid, pct, scale, ticks } from './figkit'
import { TipG } from '../Tip'

export default function VisionPanel({ vision }: { vision: VisionTest }) {
  const init = vision['TEST-VIS-INIT']
  const pts = Object.keys(init).sort()
  const ymax = Math.max(0.1, ...pts.flatMap((p) => [init[p].yes_dot, init[p].yes_empty])) * 1.15
  const L = 40, T = 14, B = 170, y = scale(0, ymax, B, T)
  const li = vision.lc10a_interaction
  return (
    <svg viewBox="0 0 330 250" style={{ maxWidth: 460 }} role="img" aria-label="The moving dot's effect on song, and on LC10a under arousal">
      <Grid x0={L} x1={200} y={y} values={ticks(0, ymax, 0.1)} fmt={(v) => `${Math.round(v * 100)}%`} />
      {pts.map((p, i) => {
        const gx = L + 16 + i * 76, r = init[p]
        return (
          <g key={p}>
            {([['empty', r.yes_empty, C.muted], ['dot', r.yes_dot, C.da]] as [string, number, string][]).map(([lab, v, col], j) => (
              <TipG key={lab} data-bar={`${p}:${lab}`} tip={`${p === '0' ? 'low' : 'high'} cue rate, ${lab}: ${pct(v)}; change ${r.change_z.toFixed(2)} z ` +
                  `[${r.ci.map((q) => q.toFixed(2)).join(', ')}], ${r.reading}`}>
                <rect x={gx + j * 26} y={y(v)} width={22} height={Math.max(0.8, B - y(v))} fill={col} opacity={j ? 1 : 0.55} />
              </TipG>
            ))}
            <text x={gx + 24} y={B + 16} textAnchor="middle" className="sm">{p === '0' ? 'low cue rate' : 'high cue rate'}</text>
          </g>
        )
      })}
      <g transform={`translate(${L} ${B + 34})`}>
        <rect width={10} height={10} fill={C.muted} opacity={0.55} /><text x={14} y={9} className="sm">empty</text>
        <rect x={64} width={10} height={10} fill={C.da} /><text x={78} y={9} className="sm">moving dot</text>
      </g>
      <g transform="translate(214 30)">
        <text className="lab" style={{ fontWeight: 600 }}>Gain on the cue?</text>
        <text y={20} className="sm">LC10a dot effect,</text>
        <text y={34} className="sm">aroused minus rest:</text>
        <text y={58} style={{ font: '600 18px var(--font-head)', fill: C.text }}>{li.interaction.toFixed(2)}</text>
        <text y={76} className="sm">{`[${li.ci.map((q) => q.toFixed(2)).join(', ')}]`}</text>
        <text y={98} className="sm" style={{ fill: vision['TEST-VIS-GAIN'] ? C.yes : C.no, fontWeight: 600 }}>
          {`TEST-VIS-GAIN: ${vision['TEST-VIS-GAIN'] ? 'pass' : 'fail'}`}</text>
      </g>
    </svg>
  )
}
