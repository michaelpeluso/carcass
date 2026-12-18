// The dating page's right column (user 2026-12-16: "scientific data and visuals are the underlying goal"): his last
// try replayed in the real brain; his chance try by try; the chance of a yes at every mood and scent step on the saved
// grid, with the chat's path; push against brake at P1 on his last try. All of it fits the
// screen without scrolling (user 2026-12-16): the charts shrink to fit. Plain labels on top, numbers of
// science in mono detail lines and "Setup & details". Every rate is a cell of /api/dating/table (table.ts).
import { useContext, useEffect, useState } from 'react'
import Brain3D from '../Brain3D'
import { Cite } from '../Cite'
import { PopButton } from '../PanelHelp'
import { HoverTip } from '../Tip'
import type { EncounterResult, Her, Him, Kind, Layout } from '../../types'
import { LADDER, MOOD, ProfileContext, chanceGrid, keyOf, metersOf, useTable, type Meters } from './table'

const pct = (v: number) => `${Math.round(100 * v)}%`
type Encounter = EncounterResult

/** One tap, as the page keeps it: where he was and what he answered. */
export interface Try { mood: Kind; step: number; chance: number; lo: number; hi: number; yes: boolean }

/** The list icon's two halves, reused beside the charts so each colour explains itself: a green ring as long as a
 *  chance, a blue fill as high as a mood (0 flat .. 1 keenest). */
export function ChanceMark({ v, size = 22 }: { v: number; size?: number }) {
  const h = size / 2, r = h - 2, L = 2 * Math.PI * r
  return (
    <svg className="dt-mark" viewBox={`0 0 ${size} ${size}`} width={size} height={size} aria-hidden>
      <circle cx={h} cy={h} r={r} className="ring-bg" />
      <circle cx={h} cy={h} r={r} className="ring" strokeDasharray={`${v * L} ${L}`} transform={`rotate(-90 ${h} ${h})`} />
    </svg>
  )
}
export function MoodFill({ x, y, r, level, id }: { x: number; y: number; r: number; level: number; id: string }) {
  return (
    <g className="dt-moodfill">
      <defs><clipPath id={id}><circle cx={x} cy={y} r={r} /></clipPath></defs>
      <circle cx={x} cy={y} r={r} className="well" />
      <rect x={x - r} width={2 * r} y={y + r - 2 * r * level} height={2 * r * level} clipPath={`url(#${id})`} className="mood" />
    </g>
  )
}

export function useReplay(enc: Encounter | null, key = 0): number {
  const [frame, setFrame] = useState(0)
  useEffect(() => {
    if (!enc) return
    let f = 0; setFrame(0)
    const t = setInterval(() => { f += 1; setFrame(f); if (f >= enc.n_frames - 1) clearInterval(t) }, 45)
    return () => clearInterval(t)
  }, [enc, key])
  return frame
}

/** His last try in the real brain (the dashboard's 3D cloud), with the four groups' spikes under it. */
const TRACE: [string, string, string][] = [['f_cells_fore', 'your scent (F cells)', 'var(--c-scent)'], ['p1', 'decision (P1)', 'var(--c-p1)'],
  ['mal', 'brake (mAL)', 'var(--c-brake)'], ['song_dn', 'song command', 'var(--c-chance)']]
export function BrainPanel({ layout, enc, frame, busy, onReplay, compact = false }: { layout: Layout | null; enc: Encounter | null
  frame: number; busy: boolean; onReplay: () => void; compact?: boolean }) {
  return (
    <div className="dt-plate dt-brainp">
      <div className="dt-k">HIS BRAIN · LAST TRY <button type="button" className="pop-btn" onClick={onReplay} disabled={!enc}>replay</button></div>
      {!compact && <div className="dt-brainbox">
        {layout ? <Brain3D layout={layout} result={enc as unknown as EncounterResult} frame={frame} transparent />
          : <div className="small muted dt-empty">The brain shows when the app server is running.</div>}
        {busy && <span className="dt-brain-busy tiny">running his try…</span>}
      </div>}
      {enc ? <div className="dt-traces" title="spikes per 10 ms frame; dashed line: he touches you; number: spikes after touch">{TRACE.map(([g, label, colour]) => {
        const s = enc.groups[g] ?? []
        const max = Math.max(1, ...s)
        const pts = s.map((v, i) => `${(100 * i) / Math.max(1, s.length - 1)},${20 - (20 * v) / max}`).join(' ')
        return (
          <div key={g} className="dt-trace"><span className="lab tiny" style={{ color: colour }}>{label}</span>
            <svg viewBox="0 0 100 20" preserveAspectRatio="none"><polyline points={pts} fill="none" style={{ stroke: colour }}
              strokeWidth={1.2} vectorEffect="non-scaling-stroke" />
              <line x1={(100 * enc.pre_frames) / enc.n_frames} x2={(100 * enc.pre_frames) / enc.n_frames} y1={0} y2={20} className="touch" vectorEffect="non-scaling-stroke" />
              <line x1={(100 * frame) / enc.n_frames} x2={(100 * frame) / enc.n_frames} y1={0} y2={20} className="now" vectorEffect="non-scaling-stroke" /></svg>
            <span className="tiny mono">{s.slice(enc.pre_frames).reduce((a, b) => a + b, 0)}</span></div>)
      })}</div>
        : <div className="small muted">{busy ? 'Running his try…' : 'His next try replays here.'}</div>}
    </div>
  )
}

/** The chance of a yes on one try for every mood (rows) and your scent step (columns) on the saved grid, the chat's
 *  path through it, and the fly measured near each mood. */
export function WhereHeIs({ him, her, trail }: { him: Him | null; her: Her | null; trail: Try[] }) {
  const t = useTable()
  if (!him || !her) return null
  const grid = chanceGrid(t, her)
  const row = LADDER.indexOf(him.motivation === 'mal_silenced' ? 'typical' : him.motivation)
  const W = 22, H = 20, X0 = 72, T = 12
  const pts = trail.filter((t) => t.mood !== 'mal_silenced').map((t) => [X0 + (t.step - 0.5) * W, T + (LADDER.indexOf(t.mood) + 0.5) * H])
  return (
    <div className="dt-plate grow">
      <div className="dt-k">CHANCE OF A YES · HIS MOOD × YOUR SCENT
        <PopButton label="Setup & details" title="Chance of a yes">
          <p className="small">Each cell is the share of {t.seeds} saved taps that sang, at one mood (his dopamine brake on P1
            <Cite paper="zhang2018" />)
            and one step of your scent, in your current situation. The box is where he is now; the line is this chat's path.
            The right column gives the real fly measured nearest each mood, at a virgin female <Cite paper="zhang2018" extra="Table S1" />.</p>
          <table className="setup"><tbody>{LADDER.map((k) => <tr key={k}><th>{MOOD[k]}</th><td>{t.levels[k][0]}. {t.levels[k][1]}</td></tr>)}</tbody></table>
        </PopButton>
      </div>
      <svg className="dt-heat" viewBox={`0 0 ${X0 + 10 * W + 62} ${T + 5 * H + 22}`} preserveAspectRatio="xMidYMin meet">
        <text x={X0 - 16} y={8} className="ax mood" textAnchor="end">his mood</text>
        <text x={X0 + 10 * W + 4} y={8} className="ax">real fly</text>
        {grid.map((r, i) => <g key={i}>
          <text x={X0 - 16} y={T + (i + 0.5) * H + 3.5} className="ax mood" textAnchor="end">{MOOD[LADDER[i]]}</text>
          <MoodFill x={X0 - 8} y={T + (i + 0.5) * H} r={5} level={1 - i / (LADDER.length - 1)} id={`heat-mood-${i}`} />
          {r.map((v, j) => <HoverTip key={j} className="dt-tip" tip={<><b className="chance">{pct(v)}</b> chance of a yes
            <div className="tiny muted">{MOOD[LADDER[i]]} · your scent {j + 1} of 10</div></>}>
            <rect x={X0 + j * W} y={T + i * H} width={W - 1} height={H - 1} className="cell"
              style={{ fill: `rgba(116, 199, 146, ${0.08 + 0.92 * Math.min(1, v / 0.6)})` }} /></HoverTip>)}
          <text x={X0 + 10 * W + 4} y={T + (i + 0.5) * H + 3.5} className="fly">{t.fly[LADDER[i]] ?? '–'}</text>
        </g>)}
        {pts.length > 1 && <polyline points={pts.map((p) => p.join(',')).join(' ')} className="path" />}
        {pts.map((p, i) => <circle key={i} cx={p[0]} cy={p[1]} r={2} className="dot" />)}
        <rect x={X0 + (her.step - 1) * W - 1} y={T + row * H - 1} width={W + 1} height={H + 1} className="here" />
        {t.female_hz.map((_, j) => <text key={j} x={X0 + (j + 0.5) * W} y={T + 5 * H + 10} className="ax scent" textAnchor="middle">{j + 1}</text>)}
        <text x={X0 + 5 * W} y={T + 5 * H + 20} className="ax scent" textAnchor="middle">your scent →</text>
      </svg>
    </div>
  )
}

/** His chance, try by try: the saved rate at each try (with its 95% range) and what he answered. */
export function ChanceTrail({ trail, m }: { trail: Try[]; m: Meters | null }) {
  const table = useTable()
  const n = Math.max(trail.length, 6)
  const x = (i: number) => 30 + (i * 262) / Math.max(1, n - 1)
  const top = trail.some((t) => t.hi > 0.62) ? 1 : 0.6   // a no-brakes male can pass 60%: then the scale runs to 100%
  const y = (v: number) => 70 - (v * 60) / top
  const band = trail.length > 1 ? [...trail.map((t, i) => `${x(i)},${y(t.hi)}`), ...[...trail].reverse().map((t, i) => `${x(trail.length - 1 - i)},${y(t.lo)}`)].join(' ') : ''
  return (
    <div className="dt-plate grow">
      <div className="dt-k">CHANCE OF A YES · EACH TRY
        <PopButton label="Setup & details" title="Chance of a yes, each try">
          <p className="small">Each try is one saved tap. A real male decides on each tap like a coin flip whose odds are
            set by his motivation, the same on every tap <Cite paper="zhang2018" />. The chance is the share of the {table.seeds}
            saved taps at his mood and your scent that sang; the band is its 95% range; a filled dot is a yes.</p>
        </PopButton>
      </div>
      {m && <div className="dt-now"><ChanceMark v={m.chance.value} /><b>{pct(m.chance.value)}</b><span className="small">chance of a yes on his next try</span></div>}
      <svg className="dt-trail" viewBox="0 0 300 80" preserveAspectRatio="xMidYMin meet">
        {(top === 1 ? [0, 0.5, 1] : [0, 0.3, 0.6]).map((v) => <g key={v}><line x1={26} x2={292} y1={y(v)} y2={y(v)} className="grid" /><text x={0} y={y(v) + 3} className="ax">{pct(v)}</text></g>)}
        {band && <polygon points={band} className="band" />}
        {trail.length > 1 && <polyline points={trail.map((t, i) => `${x(i)},${y(t.chance)}`).join(' ')} className="line" />}
        {trail.map((t, i) => <HoverTip key={i} className="dt-tip" tip={<><b className="chance">{pct(t.chance)}</b> chance on try {i + 1}, then {t.yes ? 'yes' : 'no'}
          <div className="tiny muted mono">95% range {pct(t.lo)}–{pct(t.hi)}</div></>}>
          <circle cx={x(i)} cy={y(t.chance)} r={3.2} className={t.yes ? 'yes' : 'no'} /></HoverTip>)}
      </svg>
    </div>
  )
}

/** Push against brake at P1, the decision cells (Kallman 2015; Zhang 2018), on his last try, and P1's own spikes. A
 *  push-brake map of every cell was tried and dropped (user 2026-12-16: unclear, and it repeated the heatmap). */
export function PushBrake({ m }: { m: Meters | null }) {
  const t = useTable()
  if (!m) return null
  return (
    <div className="dt-plate">
      <div className="dt-k">PUSH AGAINST BRAKE · P1
        <span className="dt-lamp"><i className={m.singing ? 'on' : ''} />{m.singing ? 'he sang' : 'no song'}</span>
        <PopButton label="Setup & details" title="Push against brake">
          <p className="small">At his mood and your scent now: the excitation (push) and inhibition (brake) reaching the
            P1 decision cells during a tap <Cite paper="kallman2015" /><Cite paper="clowney2015" />, each neuron&rsquo;s spikes
            times its synapses onto P1, per P1 neuron, averaged over the {t.seeds} saved taps; and P1&rsquo;s own spikes, the cells
            whose activity sets a lasting courtship state <Cite paper="hoopfer2015" />. Female scent excites P1 and also
            drives the mAL cells that inhibit it <Cite paper="kallman2015" />; his dopamine makes P1 less sensitive to that
            inhibition <Cite paper="zhang2018" />. The light shows whether his song command neurons fired on his last
            try <Cite paper="vonphilipsborn2011" />.</p>
          <p className="small">Push minus brake is not the whole answer: males with mAL silenced have about the same
            balance as very eager ones but say yes far more, so some of mAL&rsquo;s effect bypasses P1.</p>
        </PopButton>
      </div>
      <div className="dt-tug"><span className="lab small brake">brake</span>
        <span className="half l"><i style={{ width: `${m.brake.scaled}%` }} /></span><span className="mid" />
        <span className="half r"><i style={{ width: `${m.push.scaled}%` }} /></span><span className="lab small push">push</span></div>
      <div className="dt-tug-n tiny mono"><span className="brake">{Math.round(m.brake.value)} inhibition</span><span>P1 {m.arousal.value.toFixed(1)} spikes</span><span className="push">{Math.round(m.push.value)} excitation</span></div>
    </div>
  )
}

/** The crowd (user 2026-12-16): one row per mood, one dot per male; filled = he said yes, hollow = not yet,
 *  grey = logged off, ringed = the one you're looking at; at the right, the chance each of them has on one try. Males
 *  of one mood share that chance, so the split in a row is luck: the same brain state, different answers. Click a dot
 *  to open his chat. */
export function CrowdChart({ males, her, selected, onSelect, ended }: { males: Him[]; her: Her | null; selected: string | null
  onSelect: (k: string) => void; ended: Set<string> }) {
  const t = useTable()
  const names = useContext(ProfileContext)
  if (!her || !males.length) return null
  const rows: Kind[] = [...LADDER, 'mal_silenced' as Kind].filter((k) => males.some((m) => m.motivation === k))
  const H = 14, X0 = 72, D = 11, T = 2
  return (
    <div className="dt-plate">
      <div className="dt-k">THE CROWD · WHO SAID YES</div>
      <svg className="dt-crowdc" viewBox={`0 0 300 ${T + rows.length * H + 2}`}>
        {rows.map((k, i) => {
          const y = T + (i + 0.5) * H
          const ms = males.filter((m) => m.motivation === k).sort((a, b) => Number(b.matched) - Number(a.matched))
          const yes = ms.filter((m) => m.matched).length
          const c = metersOf(t, ms[0], her).chance.value
          const lv = LADDER.indexOf(k)
          return (
            <g key={k}>
              <text x={X0 - 16} y={y + 3} className="ax mood" textAnchor="end">{MOOD[k]}</text>
              {lv >= 0 && <MoodFill x={X0 - 8} y={y} r={4} level={1 - lv / (LADDER.length - 1)} id={`crowd-mood-${i}`} />}
              {ms.map((m, j) => {
                const key = keyOf(m)
                return (
                  <HoverTip key={key} className="dt-tip" tip={<><b>{names[key]?.name}</b> · {m.matched ? 'said yes' : ended.has(key) ? 'logged off' : 'not yet'}</>}>
                    <circle cx={X0 + 4 + j * D} cy={y} r={3.8} onClick={() => onSelect(key)}
                      className={`${m.matched ? 'yes' : ended.has(key) ? 'off' : 'no'}${key === selected ? ' sel' : ''}`} />
                  </HoverTip>)
              })}
              <text x={X0 + 4 + 10 * D + 4} y={y + 3} className="ax">{yes} of {ms.length}</text>
              <text x={296} y={y + 3} className="ax chance" textAnchor="end">{pct(c)} a try</text>
            </g>)
        })}
      </svg>
    </div>
  )
}
