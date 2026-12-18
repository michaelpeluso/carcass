// The Mind page's interactive figures (DEC-053, mockup E approved 2026-11-30): each draws saved results from the
// payload (GET /api/mind) and lets the reader step through them. Nothing here computes a result; the figures only
// pick which saved rate to show. Colours come from the theme's CSS variables, so both page styles work.
import { useState } from 'react'
import type { LadderRung, MindCell } from '../../types'
import { C, PROFILE_LABEL, pct, scale } from './figkit'
import { TipG } from '../Tip'

/** Segmented buttons that never change size (the app's control rule, round 10). */
export function Seg({ options, value, onChange, label }: { options: string[]; value: number; onChange: (i: number) => void;
  label: string }) {
  return (
    <div className="seg" role="group" aria-label={label}>
      {options.map((o, i) => <button key={o} type="button" className={i === value ? 'on' : ''} aria-pressed={i === value}
        onClick={() => onChange(i)}>{o}</button>)}
    </div>
  )
}

function Axis({ x, y0, y1, values, fmt = (v) => `${v}%` }: { x: (v: number) => number; y0: number; y1: number;
  values: number[]; fmt?: (v: number) => string }) {
  return (
    <g>
      {values.map((v) => (
        <g key={v}>
          <line x1={x(v)} x2={x(v)} y1={y0} y2={y1} stroke={C.line} strokeDasharray={v ? '2 3' : undefined} />
          <text x={x(v)} y={y1 + 14} textAnchor="middle" className="tk">{fmt(v)}</text>
        </g>
      ))}
    </g>
  )
}

// ---- Fig. 1: from bare wiring to a fly-like choice ------------------------------------------------------------------

export const LADDER_STEPS: { rung: LadderRung['rung']; label: string; text: string }[] = [
  { rung: 'm0', label: 'Wiring alone',
    text: 'The bare connectome sings to every male, mated female and cVA-scented female, and never to a virgin. The ' +
      'female-pheromone cells release glutamate, which the transmitter rule reads as inhibitory.' },
  { rung: 'm0a', label: '+ resting activity',
    text: 'With the sensory neurons firing at their measured resting rates, the bare wiring sings before every tap ' +
      'begins, so no tap can be scored as a yes or a no.' },
  { rung: 'm1', label: '+ electrical synapses',
    text: 'Electrical synapses in the antennal lobe let virgin females drive some song, while every other partner still ' +
      'drives it on every tap.' },
  { rung: 'm2', label: '+ receptor signs',
    text: 'Making the female-pheromone cells and vAB3 excitatory lifts virgins further, yet males stay near the ceiling. ' +
      'The corrections add sensitivity without adding selectivity.' },
  { rung: 'corrected', label: 'Corrected †',
    text: 'Measured cue rates, the Gr32a cue and a fitted cVA gain silence almost every partner. Song to virgins now ' +
      'matches a fly that cannot sense dopamine, but the model holds no preference.' },
  { rung: 'dopamine', label: '+ dopamine †',
    text: 'The dopamine mechanism raises song to virgins while song to males stays low. Only the virgin rate was fitted, ' +
      'and for the first time the model prefers the partner a fly prefers.' },
]
const LADDER_PROFILES = ['virgin_female', 'or67d_female', 'mated_female', 'male', 'no_cue']

export function LadderFig({ ladder, flyTarget }: { ladder: LadderRung[]; flyTarget: number }) {
  const [i, setI] = useState(LADDER_STEPS.length - 1)
  const step = LADDER_STEPS[i]
  const rung = ladder.find((r) => r.rung === step.rung)
  const W = 760, L = 150, R = 56, h = 34, T = 6, x = scale(0, 1, L, W - R)
  const yes = (p: string) => rung?.cells.find((c) => c.profile === p)?.yes ?? null
  const fill = step.rung === 'dopamine' ? C.da : step.rung === 'm0' ? C.no : 'var(--bar2)'
  return (
    <>
      <Seg label="Model step" options={LADDER_STEPS.map((s) => s.label)} value={i} onChange={setI} />
      <svg viewBox={`0 0 ${W} ${T + h * 5 + 24}`} role="img" aria-label={`Yes rate per partner, ${step.label}`}>
        <Axis x={(v) => x(v / 100)} y0={T} y1={T + h * 5} values={[0, 25, 50, 75, 100]} />
        {LADDER_PROFILES.map((p, k) => {
          const v = yes(p), y = T + k * h
          return (
            <g key={p}>
              <text x={L - 8} y={y + h * 0.62} textAnchor="end">{PROFILE_LABEL[p]}</text>
              {v !== null && <rect x={x(0)} y={y + h * 0.2} width={Math.max(x(v) - x(0), 2)} height={h * 0.6} fill={fill}
                style={{ transition: 'width .35s' }} />}
              <text x={v === null ? x(0) + 8 : x(v) + 6} y={y + h * 0.64} className={v === null ? 'sm' : ''}
                fontWeight={v === null ? 400 : 600}>{v === null ? 'already singing' : pct(v)}</text>
            </g>
          )
        })}
        <line x1={x(flyTarget)} x2={x(flyTarget)} y1={T + 1} y2={T + h - 1} stroke="var(--fly)" strokeWidth={3} />
        <text x={x(flyTarget)} y={T + h + 8} textAnchor="middle" className="sm" style={{ fill: 'var(--fly)' }}>fly {pct(flyTarget)}</text>
        <line x1={x(0)} x2={x(0)} y1={T} y2={T + h * 5} stroke={C.text} />
      </svg>
      <p className="readout"><b>{step.label.replace(' †', '')}.</b> {step.text}</p>
    </>
  )
}

// ---- Fig. 2: dopamine as a dial --------------------------------------------------------------------------------------

export function DialFig({ sweep, fitted, flyNone, flyTarget }: { sweep: [number, number, number, number, number, number][];
  fitted: { g: number; yes: number } | null; flyNone: number; flyTarget: number }) {
  const pts = [...sweep.map(([g, , , r]) => ({ g, yes: r, fit: false })), ...(fitted ? [{ ...fitted, fit: true }] : [])]
    .sort((a, b) => b.g - a.g)
  const start = Math.max(0, pts.findIndex((p) => p.fit))
  const [i, setI] = useState(start)
  const p = pts[i]
  const W = 330, H = 230, L = 38, R = 74, T = 14, B = 36, x = scale(1, 0, L, W - R), y = scale(0, 0.6, H - B, T)
  const flyLines: [number, string][] = [[flyNone, 'fly, no DopR2'], [flyTarget, 'fly, wild type']]
  return (
    <div className="dial">
      <div className="dial-top">
        <div className="big">{pct(p.yes)}</div>
        <div className="sm-cap">virgin female, yes per tap, with mAL inhibition of P1 at{' '}
          <b>{Math.round(p.g * 100)}%{p.fit ? ' (fitted)' : ''}</b></div>
      </div>
      <input id="dial" aria-label="mAL inhibition of P1" type="range" min={0} max={pts.length - 1} step={1} value={i}
        onChange={(e) => setI(+e.target.value)} />
      <div className="dial-ends"><span>100%, no dopamine effect</span><span>0%, none left</span></div>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Virgin-female yes rate against the mAL to P1 gain">
        {[0, 0.2, 0.4, 0.6].map((v) => <g key={v}><line x1={L} x2={W - R} y1={y(v)} y2={y(v)} stroke={C.line}
          strokeDasharray={v ? '2 3' : undefined} /><text x={L - 6} y={y(v) + 3} textAnchor="end" className="tk">{pct(v)}</text></g>)}
        {[1, 0.8, 0.6, 0.4, 0.2, 0].map((g) => <text key={g} x={x(g)} y={H - B + 16} textAnchor="middle" className="tk">
          {Math.round(g * 100)}%</text>)}
        <text x={(L + W - R) / 2} y={H - 6} textAnchor="middle" className="sm">mAL inhibition of P1 (gain)</text>
        {flyLines.map(([f, lab]) => <g key={lab}>
          <line x1={L} x2={W - R} y1={y(f)} y2={y(f)} stroke="var(--fly)" strokeDasharray="4 3" />
          <text x={W - R + 6} y={y(f) + 3} className="sm" style={{ fill: 'var(--fly)' }}>{lab}</text></g>)}
        <polyline fill="none" stroke={C.da} strokeWidth={2} points={pts.map((q) => `${x(q.g)},${y(q.yes)}`).join(' ')} />
        {pts.map((q, k) => <g key={k}><circle cx={x(q.g)} cy={y(q.yes)} r={k === i ? 7 : 4} fill={k === i ? C.da : C.panel}
          stroke={C.da} strokeWidth={1.5} />
          {k === i && <text x={x(q.g)} y={y(q.yes) - 12} textAnchor="middle" fontWeight={600}>{pct(q.yes)}</text>}</g>)}
      </svg>
    </div>
  )
}

// ---- Fig. 3: willingness against discrimination ---------------------------------------------------------------------

export interface SdtPoint { name: string; d: number; c: number; note: string; kind: 'wire' | 'da' | 'oa' }

export function SdtFig({ points, smallest }: { points: SdtPoint[]; smallest: number }) {
  const W = 340, H = 230, x = scale(-0.5, 2, 44, W - 12), y = scale(1.8, 0.3, 14, H - 30)
  const fitted = points.find((p) => p.kind === 'da')
  const fill = (k: SdtPoint['kind']) => (k === 'wire' ? 'var(--bar2)' : k === 'oa' ? 'var(--warn)' : C.da)
  const wire = points.find((p) => p.kind === 'wire')
  const letter = (k: number) => String.fromCharCode(65 + k)
  const place: [number, number][] = [[12, 4], [-12, -6], [12, 4], [-12, 16]]     // label offsets so close points stay legible
  return (
    <>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Criterion against sensitivity for each state">
        {fitted && <rect x={x(fitted.d - smallest)} y={y(fitted.c + smallest)} width={x(fitted.d + smallest) - x(fitted.d - smallest)}
          height={y(fitted.c - smallest) - y(fitted.c + smallest)} fill={C.weak} />}
        {[0, 1, 2].map((d) => <g key={d}><line x1={x(d)} x2={x(d)} y1={10} y2={H - 30} stroke={C.line} strokeDasharray="2 3" />
          <text x={x(d)} y={H - 14} textAnchor="middle" className="tk">d′ {d}</text></g>)}
        {[0.5, 1, 1.5].map((c) => <g key={c}><line x1={40} x2={W - 12} y1={y(c)} y2={y(c)} stroke={C.line} strokeDasharray="2 3" />
          <text x={36} y={y(c) + 3} textAnchor="end" className="tk">c {c}</text></g>)}
        {wire && fitted && <line x1={x(wire.d)} y1={y(wire.c)} x2={x(fitted.d)} y2={y(fitted.c)} stroke={C.da} strokeWidth={1.5}
          strokeDasharray="4 3" />}
        {points.map((p, k) => {
          const [dx, dy] = place[k % place.length]
          return (
            <g key={p.name}>
              <circle cx={x(p.d)} cy={y(p.c)} r={6.5} fill={fill(p.kind)} stroke={C.panel} strokeWidth={2} />
              <text x={x(p.d) + dx} y={y(p.c) + dy} textAnchor={dx > 0 ? 'start' : 'end'} fontWeight={700}>{letter(k)}</text>
            </g>
          )
        })}
      </svg>
      <ol className="ptlist">
        {points.map((p, k) => <li key={p.name}><b className="pl">{letter(k)}</b><div><b>{p.name}</b>{' '}
          <span className="mono">d′ {p.d.toFixed(2)}, c {p.c.toFixed(2)}</span>. {p.note}</div></li>)}
      </ol>
    </>
  )
}

// ---- Fig. 4: silence a population ------------------------------------------------------------------------------------

export interface Lesion { label: string; condition: string; cells: MindCell[]; fly: (null | 'up' | 'down')[]; text: string }
const LESION_PROFILES = ['virgin_female', 'mated_female', 'male']

export function LesionFig({ lesions, intact }: { lesions: Lesion[]; intact: MindCell[] }) {
  const [i, setI] = useState(1)
  const les = lesions[i]
  const W = 760, L = 130, R = 130, h = 40, T = 6, x = scale(0, 1, L, W - R)
  const rate = (cells: MindCell[], p: string) => cells.find((c) => c.profile === p)?.yes ?? 0
  return (
    <>
      <Seg label="Population silenced" options={lesions.map((l) => l.label)} value={i} onChange={setI} />
      <svg viewBox={`0 0 ${W} ${T + h * 3 + 24}`} role="img" aria-label={`Yes rate per partner, ${les.label}`}>
        <Axis x={(v) => x(v / 100)} y0={T} y1={T + h * 3} values={[0, 25, 50, 75, 100]} />
        {LESION_PROFILES.map((p, k) => {
          const v = rate(les.cells, p), b = rate(intact, p), y = T + k * h
          const moved = v < b - 0.01 ? 'down' : v > b + 0.01 ? 'up' : 'flat'
          const col = i === 0 ? 'var(--bar2)' : moved === 'down' ? C.no : moved === 'up' ? C.yes : C.da
          const fly = les.fly[k]
          return (
            <g key={p}>
              <text x={L - 8} y={y + h * 0.62} textAnchor="end">{PROFILE_LABEL[p]}</text>
              <rect x={x(0)} y={y + h * 0.18} width={x(b) - x(0)} height={h * 0.64} fill="none" stroke="var(--bar2)" strokeDasharray="3 2" />
              <rect x={x(0)} y={y + h * 0.28} width={Math.max(x(v) - x(0), 2)} height={h * 0.44} fill={col} style={{ transition: 'width .35s' }} />
              <text x={x(Math.max(v, b)) + 6} y={y + h * 0.64} fontWeight={600}>{pct(v)}</text>
              {fly && <text x={W - R + 24} y={y + h * 0.64} className="sm"
                style={{ fill: moved === fly ? 'var(--yes)' : 'var(--no)' }}>{moved === fly ? '✓' : '✗'} fly {fly === 'up' ? '↑' : '↓'}</text>}
            </g>
          )
        })}
        <line x1={x(0)} x2={x(0)} y1={T} y2={T + h * 3} stroke={C.text} />
      </svg>
      <p className="readout"><b>{les.label}.</b> {les.text}</p>
    </>
  )
}

// ---- Fig. 5: build a partner from cues -------------------------------------------------------------------------------

export const CUE_ORDER = ['f_cells_fore', 'm_cells_fore', 'gr32a_grn', 'or67d_orn']
const CUE_NAME: Record<string, string> = { f_cells_fore: 'female taste', m_cells_fore: 'male taste', gr32a_grn: 'Gr32a taste',
  or67d_orn: 'cVA smell' }

/** Each cue group's colour (theme variables, so both page styles work). */
export const CUE_COLOR: Record<string, string> = { f_cells_fore: 'var(--cue-f)', m_cells_fore: 'var(--cue-m)',
  gr32a_grn: 'var(--cue-g)', or67d_orn: 'var(--cue-o)' }

export function CueFig({ mixtures, held }: { mixtures: Record<string, number>; held: string[] }) {
  const rows = Object.entries(mixtures).sort((a, b) => b[1] - a[1])
  const W = 760, M = 22, L = 120, R = 70, h = 22, T = 34, x = scale(0, 0.5, L, W - R)
  const mx = (j: number) => 14 + j * M                         // the four cue columns
  return (
    <svg viewBox={`0 0 ${W} ${T + h * rows.length + 24}`} role="img" aria-label="Yes rate for every cue mixture">
      {CUE_ORDER.map((c, j) => (
        <g key={c} transform={`translate(${14 + j * 160}, 4)`}>
          <rect width={12} height={12} fill={CUE_COLOR[c]} />
          <text x={18} y={10.5} fontSize={12}>{CUE_NAME[c]}</text>
        </g>
      ))}
      <Axis x={(v) => x(v / 100)} y0={T} y1={T + h * rows.length} values={[0, 10, 20, 30, 40, 50]} />
      {rows.map(([k, v], i) => {
        const y = T + i * h, cues = k ? k.split('+') : []
        return (
          <TipG key={k || 'none'} tip={k ? CUE_ORDER.filter((c) => cues.includes(c)).map((c) => CUE_NAME[c]).join(' + ') : 'no partner'}>
            {CUE_ORDER.map((c, j) => cues.includes(c)
              ? <rect key={c} x={mx(j) - 6} y={y + h / 2 - 6} width={12} height={12} fill={CUE_COLOR[c]} />
              : <rect key={c} x={mx(j) - 5.5} y={y + h / 2 - 5.5} width={11} height={11} fill="none" stroke={C.line} />)}
            <rect x={x(0)} y={y + h * 0.18} width={Math.max(x(v) - x(0), 1.5)} height={h * 0.64} fill="var(--bar2)" />
            <text x={x(v) + 6} y={y + h * 0.7} fontSize={11.5} fontWeight={600}>{pct(v)}</text>
            {held.includes(k) && <text x={W - R + 12} y={y + h * 0.7} className="sm" fontStyle="italic">held out</text>}
          </TipG>
        )
      })}
      <line x1={x(0)} x2={x(0)} y1={T} y2={T + h * rows.length} stroke={C.text} />
    </svg>
  )
}

// ---- Fig. 6: held-out tests ------------------------------------------------------------------------------------------

export function HeldOutFig({ rows }: { rows: { label: string; intact: number; without: number; fly: string }[] }) {
  const W = 760, L = 210, R = 190, h = 38, T = 6, x = scale(0, 0.2, L, W - R)
  return (
    <svg viewBox={`0 0 ${W} ${T + h * rows.length + 24}`} role="img" aria-label="Held-out tests, model against fly">
      <defs><marker id="ho-ar" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="var(--no)" /></marker></defs>
      <Axis x={(v) => x(v / 100)} y0={T} y1={T + h * rows.length} values={[0, 5, 10, 15, 20]} />
      {rows.map((r, k) => {
        const y = T + k * h + h / 2, flat = Math.abs(r.without - r.intact) < 0.01
        return (
          <g key={r.label}>
            <text x={L - 10} y={y + 4} textAnchor="end">{r.label}</text>
            <circle cx={x(r.intact)} cy={y} r={5} fill="var(--bar2)" />
            {!flat && <line x1={x(r.intact)} y1={y} x2={x(r.without) + (r.without < r.intact ? 7 : -7)} y2={y} stroke="var(--no)"
              strokeWidth={2} markerEnd="url(#ho-ar)" />}
            <circle cx={x(r.without)} cy={y} r={3} fill="var(--no)" />
            <text x={W - R + 16} y={y + 4} className="sm" style={{ fill: 'var(--no)' }}>
              ✗ model {r.without < r.intact - 0.01 ? '↓' : 'flat'} · fly ↑ {r.fly}</text>
          </g>
        )
      })}
    </svg>
  )
}

/** The cells of one file and condition at the high cue rate. */
export const cellsOf = (cells: MindCell[], file: string, condition: string) =>
  cells.filter((c) => c.file === file && c.condition === condition && c.point === 1)
