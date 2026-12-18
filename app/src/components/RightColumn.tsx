// The far-right column (DEC-047 dashboard, round 9): activity over time, go vs brake, the decision-centre raster and
// the chemical messengers. Every number is the run's own (group series, per-neuron frames, transmitter series); the
// front end only sums and draws them. Go vs brake shows both counts and names no winner.
import { useMemo } from 'react'
import { frameActivity } from '../playback'
import { ROLES, type GroupId } from '../sources'
import { useApp } from '../store'
import { usePalette } from '../theme'
import type { EncounterResult, Layout } from '../types'
import Module from './Module'
import { TransmitterTotals } from './Panels'

const SPARK: GroupId[] = ['f_cells_fore', 'm_cells_fore', 'vab3', 'mal', 'p1', 'song_dn']
const W = 130
const H = 20

export function sinceTouch(result: EncounterResult | null, group: string, frame: number): number {
  const s = result?.groups[group]
  if (!s) return 0
  let n = 0
  for (let f = result.pre_frames; f <= Math.min(frame, s.length - 1); f++) n += s[f]
  return n
}

export function Activity({ result, frame }: { result: EncounterResult | null; frame: number }) {
  const palette = usePalette()
  return (
    <Module code="OUT·1" title="Activity" sub="spikes / frame · peak" help="activity">
      {!result && <div className="small muted">Press Meet to see activity.</div>}
      {result && <div className="sparks">{SPARK.map((g) => {
        const s = result.groups[g] ?? []
        const peak = Math.max(1, ...s)
        const pts = s.map((v, i) => `${(i / Math.max(1, s.length - 1)) * W},${H - 2 - (v / peak) * (H - 4)}`).join(' ')
        return (
          <div key={g} className="meter-row">
            <span className="lab one">
              <span>{ROLES[g].plain}</span><small>{Math.max(0, ...s)}</small></span>
            <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" className="spark" data-group={g}>
              <line x1={(result.pre_frames / s.length) * W} x2={(result.pre_frames / s.length) * W} y1={0} y2={H}
                stroke={palette.edge} strokeOpacity={0.5} />
              <polyline points={pts} fill="none" stroke={palette.groups[g]} strokeWidth={1.3} vectorEffect="non-scaling-stroke" />
              <line x1={(frame / Math.max(1, s.length - 1)) * W} x2={(frame / Math.max(1, s.length - 1)) * W} y1={0} y2={H}
                stroke="var(--accent)" strokeWidth={1.5} />
            </svg>
          </div>
        )
      })}</div>}
    </Module>
  )
}

export function GoBrake({ result, frame }: { result: EncounterResult | null; frame: number }) {
  const palette = usePalette()
  const knobs = useApp((s) => s.knobs)
  const gain = useApp((s) => s.state.dopamine_gain)
  const fitted = knobs?.state.find((k) => k.id === 'dopamine_gain')?.fitted
  const go = sinceTouch(result, 'vab3', frame)
  const brake = sinceTouch(result, 'mal', frame)
  const full = Math.max(1, sinceTouch(result, 'vab3', Infinity), sinceTouch(result, 'mal', Infinity))
  const contact = !!result && frame >= result.pre_frames
  return (
    <Module code="OUT·2" title="Go vs brake" sub="vAB3 vs mAL, since touch" help="goBrake">
      <div className="tug">
        <span className="tug-n" data-testid="go-count">{go}</span>
        <div className="tug-bar">
          <div className="tug-half left"><i style={{ width: `${(100 * go) / full}%`, background: palette.groups.vab3 }} /></div>
          <div className="tug-mid" />
          <div className="tug-half"><i style={{ width: `${(100 * brake) / full}%`, background: palette.groups.mal }} /></div>
        </div>
        <span className="tug-n" data-testid="brake-count">{brake}</span>
      </div>
      <div className="tug-labels small muted"><span>◀ Go relay (excites P1)</span><span>Brake relay (inhibits P1) ▶</span></div>
      <div className="small muted line">{!result ? 'Press Meet to see activity.' : contact
        ? `${go} go and ${brake} brake spikes since touch.` : 'Not touching her yet.'}</div>
      <div className="tiny muted line">{gain === null || gain === undefined ? 'Wiring alone: mAL→P1 at full strength.'
        : `mAL→P1 at ${gain} of full strength${fitted !== undefined && Math.abs(gain - fitted) < 1e-9 ? ' (fitted dopamine)' : ''}.`}</div>
    </Module>
  )
}

export function Raster({ result, frame, layout }: { result: EncounterResult | null; frame: number; layout: Layout | null }) {
  const palette = usePalette()
  const rows = useMemo(() => {
    const p1 = layout?.groups.p1 ?? []
    const song = layout?.groups.song_dn ?? []
    return new Map<number, number>([...p1, ...song].map((idx, r) => [idx, r]))
  }, [layout])
  const nP1 = layout?.groups.p1?.length ?? 0
  const n = rows.size
  const width = 226
  const height = 152
  const f0 = result ? Math.max(0, result.pre_frames - 5) : 0
  const span = result ? Math.max(1, result.n_frames - f0) : 1
  const fw = width / span
  const rh = height / Math.max(1, n)
  const marks: { x: number; y: number; song: boolean }[] = []
  if (result) {
    for (let f = f0; f <= Math.min(frame, result.n_frames - 1); f++) {
      for (const idx of frameActivity(result, f).keys()) {
        const r = rows.get(idx)
        if (r !== undefined) marks.push({ x: (f - f0) * fw, y: r * rh, song: r >= nP1 })
      }
    }
  }
  return (
    <Module code="OUT·3" title="Decision cells" sub="one row per neuron" help="raster">
      <svg viewBox={`0 0 ${width} ${height}`} preserveAspectRatio="none" className="raster" data-rows={n}
        style={{ background: palette.imaging }}>
        <rect x={0} y={nP1 * rh} width={width} height={(n - nP1) * rh} fill={palette.groups.song_dn} fillOpacity={0.14} />
        {result && <line x1={(result.pre_frames - f0) * fw} x2={(result.pre_frames - f0) * fw} y1={0} y2={height}
          stroke="#ffffff" strokeOpacity={0.3} />}
        {marks.map((m, i) => (
          <rect key={i} x={m.x} y={m.y - 0.5} width={Math.max(2.5, fw - 1)} height={Math.max(2, rh)}
            fill={m.song ? palette.groups.song_dn : palette.p1Mark} />
        ))}
        {result && frame >= f0 && <line x1={(frame - f0) * fw} x2={(frame - f0) * fw} y1={0} y2={height} stroke="var(--accent)" />}
        {!result && <text x={width / 2} y={height / 2} textAnchor="middle" fontSize={10} fill="#ffffff" fillOpacity={0.6}>
          Press Meet to see activity.</text>}
      </svg>
      <div className="tiny muted"><i className="key" style={{ background: palette.p1Mark }} />{nP1} P1 (decision) +{' '}
        <i className="key" style={{ background: palette.groups.song_dn }} />{n - nP1} song command cells · {marks.length} spikes so far · from
        {' '}{result ? (result.pre_frames - f0) * result.frame_ms : 50} ms before touch; line = touch</div>
    </Module>
  )
}

export default function RightColumn({ result, frame, layout }: { result: EncounterResult | null; frame: number;
  layout: Layout | null }) {
  return (
    <div className="right-col">
      <Activity result={result} frame={frame} />
      <GoBrake result={result} frame={frame} />
      <Raster result={result} frame={frame} layout={layout} />
      <TransmitterTotals result={result} frame={frame} />
    </div>
  )
}
