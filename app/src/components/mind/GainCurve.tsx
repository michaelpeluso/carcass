// H4: virgin-female yes rate as the dopamine gain on mAL-to-P1 inhibition goes from 1 (no dopamine) to 0, with
// 95% Wilson band (from the server, ISS-031); fly rates from the ledger (Zhang et al. 2018 Table S1); the fitted gain marked as fitted.
import type { MindPayload } from '../../types'
import { C, Grid, pct, scale, ticks } from './figkit'
import { HoverTip } from '../Tip'

type Props = MindPayload['h4']

const word = (v: boolean | string | undefined) => (v === true ? 'pass' : v === false ? 'fail' : String(v ?? 'n/a'))
const pct1 = (v: number) => `${(v * 100).toFixed(1)}%`

export default function GainCurve({ sweep, fit, sweep_has_cva_bypass, fly, item }: Props) {
  const pts = [...sweep.point_1].sort((p, q) => q[0] - p[0]).map(([g, k, n, v, lo, hi]) => ({ g, k, n, v, ci: [lo, hi] }))
  const top = Math.max(fly.knockdown, ...pts.map((p) => p.ci[1]))
  const ymax = Math.ceil(top * 10) / 10
  const L = 60, R = 520, T = 16, B = 220, x = scale(1, 0, L, R), y = scale(0, ymax, B, T)
  const band = 'M' + pts.map((p) => `${x(p.g)} ${y(p.ci[1])}`).join(' L') + ' L' +
    [...pts].reverse().map((p) => `${x(p.g)} ${y(p.ci[0])}`).join(' L') + 'Z'
  const res = item.points['1']
  const modelRatio = res?.ratio ?? null, flyRatio = fly.ratio
  const diamond = (g: number, v: number, t: string) => (
    <HoverTip tip={`Fly, Zhang et al. 2018 Table S1: ${t}`}><path d={`M${x(g)} ${y(v) - 6} l6 6 l-6 6 l-6 -6z`} fill={C.text} /></HoverTip>)
  return (
    <svg viewBox="0 0 760 290" role="img" aria-label="Yes rate across the dopamine gain, model and fly">
      <Grid x0={L} x1={R} y={y} values={ticks(0, ymax, 0.1)} fmt={(v) => `${Math.round(v * 100)}%`} />
      {pts.map((p) => <text key={p.g} x={x(p.g)} y={B + 16} textAnchor="middle" className="tk">{`g = ${p.g}`}</text>)}
      <text x={x(1)} y={B + 31} textAnchor="middle" className="sm">no dopamine</text>
      <text x={x(0)} y={B + 31} textAnchor="middle" className="sm">inhibition removed</text>
      <path d={band} fill={C.weak} data-band data-lo={pts.map((p) => p.ci[0]).join(' ')}
        data-hi={pts.map((p) => p.ci[1]).join(' ')} />
      <path d={'M' + pts.map((p) => `${x(p.g)} ${y(p.v)}`).join(' L')} stroke={C.da} strokeWidth={2} fill="none" />
      {pts.map((p) => (
        <HoverTip key={p.g} tip={`g = ${p.g}: ${p.k}/${p.n} = ${pct(p.v)}`}><circle cx={x(p.g)} cy={y(p.v)} r={4} fill={C.da} /></HoverTip>))}
      {fit && (
        <g>
          <line x1={x(fit.g)} x2={x(fit.g)} y1={y(fly.target)} y2={B} stroke={C.da} strokeDasharray="2 2" />
          <HoverTip tip={`gain ${fit.g.toFixed(3)} fitted to ${pct1(fly.target)} (Zhang Table S1 row 1)`}><circle cx={x(fit.g)} cy={y(fly.target)} r={6} fill={C.panel} stroke={C.da} strokeWidth={2} /></HoverTip>
          <text x={x(fit.g) - 9} y={y(fly.target) - 10} textAnchor="end" className="sm">{`g = ${fit.g.toFixed(3)}: fitted, not a test`}</text>
        </g>
      )}
      {diamond(1, fly.no_dopamine, `no dopamine signalling to P1, ${pct1(fly.no_dopamine)}`)}
      {diamond(0, fly.knockdown, `mAL inhibition of P1 knocked down, ${pct1(fly.knockdown)}`)}
      <g transform="translate(560 24)">
        <text className="lab" style={{ fontWeight: 600 }}>Song ratio</text>
        <text y={18} className="sm">inhibition removed ÷ no dopamine</text>
        {modelRatio != null && <text y={50} style={{ font: '600 22px var(--font-head)', fill: C.da }}>{`${modelRatio.toFixed(1)}×`}</text>}
        <text x={70} y={50} className="sm">model (final)</text>
        <text y={80} style={{ font: '600 22px var(--font-head)', fill: C.text }}>{`${flyRatio.toFixed(1)}×`}</text>
        <text x={70} y={80} className="sm">fly</text>
        <text y={104} className="sm">{item.id}</text>
        <text y={118} className="sm">{`high cue rate: ${word(item.points['1']?.passes)} · low cue rate: ${word(item.points['0']?.passes)}`}</text>
        <text y={132} className="sm">{`item: ${item.passes === true ? 'passed' : 'not passed'} (every point must pass)`}</text>
        <path d="M0 152 l5 5 l-5 5 l-5 -5z" fill={C.text} /><text x={10} y={161} className="sm">fly</text>
        <circle cx={0} cy={178} r={4} fill={C.da} /><text x={10} y={182} className="sm">model, 95% band</text>
      </g>
      {!sweep_has_cva_bypass && (
        <text x={L} y={B + 52} className="sm">Sweep run before the cVA bypass; the virgin profile carries no cVA. The
          ratio uses the final model's runs.</text>
      )}
    </svg>
  )
}
