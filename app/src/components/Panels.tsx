// The dashboard's left-column cards (what he senses, change his brain), playback, the transmitter panel and the engine
// banner (DEC-047). Every number shown is a server field or a ledger level.
import { useEffect, useRef } from 'react'
import Module from './Module'
import { Segmented, TickSlider, Toggles } from './controls'
import BodyMap, { HIS_SPOTS, type Spot } from './BodyMap'
import { usePalette } from '../theme'
import { sameRun, useApp } from '../store'
import { frameAt, phaseLabel } from '../playback'
import { CUE_SHORT } from '../profiles'
import type { Cues, EncounterResult } from '../types'

export function groupLevel(result: EncounterResult | null, id: string, frame: number): number {
  const s = result?.groups[id]
  if (!s) return 0
  const peak = Math.max(1, ...s)
  return Math.max(...s.slice(Math.max(0, frame - 2), frame + 1), 0) / peak
}

/** Drives the shared frame index while playing. */
export function usePlayer() {
  const { result, playing, speed, setPlayback } = useApp()
  const start = useRef<{ t: number; f: number } | null>(null)
  useEffect(() => {
    start.current = null      // a new result, speed or play restarts the clock from the current frame
    if (!result || !playing) return
    let raf = 0
    const tick = (t: number) => {
      const { frame } = useApp.getState()
      if (!start.current) start.current = { t, f: frame }
      const f = Math.min(result.n_frames - 1,
        start.current.f + frameAt(t - start.current.t, speed, result.frame_ms, result.n_frames))
      setPlayback({ frame: f, playing: f < result.n_frames - 1 })
      if (f < result.n_frames - 1) raf = requestAnimationFrame(tick)
    }
    raf = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(raf)
  }, [result, playing, speed, setPlayback])
}

export function TransmitterTotals({ result, frame }: { result: EncounterResult | null; frame: number }) {
  const { transmitters: NT } = usePalette()
  const entries = Object.entries(result?.transmitters ?? {}).filter(([k]) => k in NT)
  const peak = Math.max(1, ...entries.flatMap(([, s]) => s))
  return (
    <Module code="OUT·4" title="Messengers" sub="whole brain, this frame" help="messengers">
      <div className="nt-bars">
        {entries.map(([k, s]) => (
          <div className="nt-bar">
            <div className="nt-well"><div className="col" style={{ height: `${2 + 98 * (s[frame] / peak)}%`, background: NT[k] }} /></div>
            <div className="muted">{k.slice(0, 4)}</div>
          </div>
        ))}
        {!entries.length && <div className="small muted">Press Meet to see activity.</div>}
      </div>
    </Module>
  )
}

const CUTS: [string, string][] = [['p1', 'P1'], ['mal', 'mAL'], ['antenna', 'antennae']]

export function StateKnobs() {
  const { knobs, state, setState, autoRerun, scheduleRerun } = useApp()
  if (!knobs) return <Module id="brain-settings" code="IN·3" title="His brain state" sub="each change copies a study"
    help="brainSettings"><div className="small muted">Knobs load from the ledger when the server is up.</div></Module>
  const change = (s: Parameters<typeof setState>[0]) => { setState(s); if (autoRerun) scheduleRerun() }
  const dop = knobs.state.find((k) => k.id === 'dopamine_gain')!
  const gaba = knobs.state.find((k) => k.id === 'gaba_gain')!
  const fitted = typeof dop.fitted === 'number' ? dop.fitted : undefined
  const lesions = state.lesions ?? []
  return (
    <Module id="brain-settings" code="IN·3" title="His brain state" sub="each change copies a study" help="brainSettings">
      <TickSlider label="Dopamine" values={dop.values as (number | null)[]} value={state.dopamine_gain ?? null}
        fitted={fitted} format={(v) => (v === null ? 'none' : `${Number(v.toFixed(3))}${v === fitted ? ' fit' : ''}`)}
        onChange={(v) => change({ dopamine_gain: v })} />
      <div className="ctl"><label>GABA ×</label>
        <Segmented label="GABA gain (ethanol-like)" value={state.gaba_gain ?? null}
          options={(gaba.values as (number | null)[]).map((v) => [v, v === null ? '1' : String(v).replace(/^0\./, '.')])}
          onChange={(v) => change({ gaba_gain: v })} />
        <span className="val">{state.gaba_gain ? 'drug' : 'sober'}</span></div>
      <div className="ctl two"><label>Cut</label>
        <Toggles items={[...CUTS.map(([id, text]) => [id, text, lesions.includes(id)] as [string, string, boolean]),
        ['octopamine', 'octopamine', !!state.octopamine_lesion]]}
          onToggle={(id) => change(id === 'octopamine' ? { octopamine_lesion: !state.octopamine_lesion }
            : { lesions: lesions.includes(id) ? lesions.filter((x) => x !== id) : [...lesions, id] })} /></div>
    </Module>
  )
}

/** Playback of the current run (round 14: one line: play, the phase, speed, auto re-run and seed; the timeline track
 * above scrubs). The Meet button under the phone runs a meeting. */
export function PlaybackControls() {
  const app = useApp()
  const { result, frame, playing, speed, autoRerun, setPlayback, seed, setSeed, meet, running, engine } = app
  // round 14: after a setting changes, Play would replay the old meeting; it runs the new settings instead
  const stale = !!result && !sameRun(app)
  return (
    <div className="playback small">
      {stale ? <button className="btn ghost play" disabled={running || engine !== 'ready'} onClick={() => meet()}>Re-run</button>
        : <button className="btn ghost play" disabled={!result} onClick={() => setPlayback({
          playing: !playing,
          frame: result && frame >= result.n_frames - 1 ? 0 : frame
        })}>{playing ? 'Pause' : 'Play'}</button>}
      <span className="mono phase">{result ? phaseLabel(result, frame) : '–'}</span>
      <label className="pb-field">Speed
        <select value={speed} aria-label="playback speed" onChange={(e) => setPlayback({ speed: Number(e.target.value) })}>
          {SPEEDS.map((v) => <option key={v} value={v}>{v}×</option>)}
        </select></label>
      <button type="button" className={`chip${autoRerun ? ' on' : ''}`}
        aria-pressed={autoRerun} onClick={() => setPlayback({ autoRerun: !autoRerun })}>
        Auto re-run</button>
      <label className="pb-field">Seed <input type="number" value={seed} min={0} aria-label="seed"
        onChange={(e) => setSeed(Number(e.target.value))} /></label>
    </div>
  )
}

const SPEEDS = [0.02, 0.05, 0.125, 0.25, 0.5, 1, 2]

/** The first word of a cue's plain name, capitalised (Female, Male, Bitter, cVA): a slider label that fits a rail. */
const cueWord = (id: string) => { const w = (CUE_SHORT[id] ?? id).split(' ')[0]; return w === w.toLowerCase() ? w[0].toUpperCase() + w.slice(1) : w }

/** Her cue levels: each cue off or at one of its ledger levels (the phone sets the named profiles at top levels). */
export function HerLevels() {
  const { cues, setCues, knobs, autoRerun, scheduleRerun } = useApp()
  const G = usePalette().groups
  const pick = (c: Cues) => { setCues(c); if (autoRerun) scheduleRerun() }
  return (
    <div className="cue-sliders">
      {knobs?.cues.map((k) => (
        <TickSlider key={k.id} label={cueWord(k.id)} colour={G[k.id]} values={[null, ...k.levels]}
          value={cues[k.id] ?? null} format={(v) => (v === null ? 'off' : `${Number(v.toFixed(1))} Hz`)}
          onChange={(v) => { const next = { ...cues }; if (v === null) delete next[k.id]; else next[k.id] = v; pick(next) }} />
      ))}
    </div>
  )
}

/** What he senses (DEC-047 dashboard): where her cues reach his sensors (a drawing), and each cue's rate in Hz above
 * rest, which is what the model is given. The sensory leaders of the flow chart end at this card (#senses-card). */
export function SensesCard({ result, frame }: { result: EncounterResult | null; frame: number }) {
  const { cues } = useApp()
  const palette = usePalette()
  const spots: Spot[] = Object.keys(cues).flatMap((id) => (HIS_SPOTS[id] ?? []).map(([x, y]) => ({
    id, x, y, label: id, level: result ? Math.max(0.2, groupLevel(result, id, frame)) : 0.6
  })))
  return (
    <Module id="senses-card" code="IN·1" title="Her signals" sub="Hz above rest, during the tap" help="senses">
      <div className="senses">
        <div className="senses-body"><BodyMap spots={spots} tint={palette.his} /></div>
        <div className="senses-ctl">
          <HerLevels />
        </div>
      </div>
    </Module>
  )
}

export function EngineBanner() {
  const { engine, error } = useApp()
  if (error) return <div className="banner">Engine error: {error}</div>
  if (engine === 'offline') return <div className="banner">Engine offline: start scripts/app/serve.py. Saved data still shows.</div>
  if (engine === 'building') return <div className="banner">Building his brain for this setup (5–15 s)…</div>
  return null
}
