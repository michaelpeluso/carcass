// This meeting (round 14: a fixed-height card under the flow chart): this meeting's answer from the server's readout
// and the saved rate for this exact fly and brain state over many meetings, always shown; a reserved model-error line
// for the moving-target scenes; how this meeting is set up against the study's standard meeting, the spike counts, n,
// interval, file and the quick rate in a "Setup & details" popover. A brain state with no saved row says so (no
// nearest row is shown); a live quick rate can estimate one.
import { CUE_SHORT, profileFor } from '../profiles'
import { dotEffect, lookupSaved } from '../savedLookup'
import { sameCues, useApp } from '../store'
import type { Cues, EncounterResult, Knobs, MaleState } from '../types'
import PanelHelp, { PopButton } from './PanelHelp'
import { SCENE_PHRASE } from './EyeWindow'
import { sinceTouch } from './RightColumn'

const pct = (v: number | null) => (v === null ? '-' : `${Math.round(100 * v)}%`)

export interface SetupRow { label: string; value: string; standard: boolean }

/** This meeting against the study's standard one (cues at their top level, fitted dopamine, nothing else changed).
 *  Reads only the store's state and the ledger's knobs; it labels choices, it computes nothing about the model. */
export function meetingSetup(cues: Cues, state: MaleState, knobs: Knobs): { rows: SetupRow[]; sentence: string } {
  const on = Object.keys(cues)
  const cueRows: SetupRow[] = on.length ? on.map((c) => {
    const k = knobs.cues.find((x) => x.id === c)
    const top = k ? k.levels[k.levels.length - 1] : cues[c]
    return { label: 'Her signals', value: `${CUE_SHORT[c] ?? c}${cues[c] === top ? '' : ` (weaker, ${cues[c]} ${k?.unit ?? ''})`}`,
      standard: cues[c] === top }
  }) : [{ label: 'Her signals', value: 'none: an empty arena', standard: true }]
  const fitted = knobs.state.find((k) => k.id === 'dopamine_gain')?.fitted
  const g = state.dopamine_gain
  const brain: SetupRow[] = [{ label: 'His brain', standard: fitted !== undefined && g === fitted,
    value: g === null || g === undefined ? 'wiring alone, no dopamine mechanism'
      : fitted !== undefined && g === fitted ? 'fitted dopamine state' : g === 0 ? 'no dopamine brake on P1' : `dopamine brake at ${g}` }]
  if (state.octopamine_lesion) brain.push({ label: 'His brain', value: 'octopamine output cut', standard: false })
  if (state.gaba_gain) brain.push({ label: 'His brain', value: `GABA ×${state.gaba_gain} (ethanol-like)`, standard: false })
  const cut: Record<string, string> = { p1: 'P1 silenced', mal: 'mAL silenced', antenna: 'antennae cut' }
  for (const l of state.lesions ?? []) brain.push({ label: 'His brain', value: cut[l] ?? `${l} silenced`, standard: false })
  const sees: SetupRow = { label: 'He sees', standard: !state.scene,
    value: state.scene ? SCENE_PHRASE[state.scene] ?? state.scene : 'no visual input (as the pheromone runs)' }
  const rows = [...cueRows, ...brain, sees]
  const name = profileFor(cues).name
  const changed = rows.filter((r) => !r.standard).map((r) => r.value)
  const sentence = changed.length === 0
    ? `${name}${on.length ? ` gives off ${on.map((c) => CUE_SHORT[c] ?? c).join(', ')}` : ' is an empty arena'} and his brain is in the study's fitted state, which is the study's standard meeting for this profile.`
    : `Unlike the study's standard meeting with ${name}, this one changes ${changed.join(', ')}.`
  return { rows, sentence }
}

export default function Verdict({ result: last, frame }: { result: EncounterResult | null; frame: number }) {
  const { saved, state, cues, knobs, quick, quickError, quickBusy, quickRate, engine, ranCues } = useApp()
  const result = last && sameCues(ranCues, cues) ? last : null   // the answer belongs to its fly (round 13)
  const row = knobs ? lookupSaved(saved, state, cues, knobs) : null
  const name = profileFor(cues).name
  const fitted = knobs?.state.find((k) => k.id === 'dopamine_gain')?.fitted
  const dotScene = !!state.scene?.startsWith('dot')
  const dot = dotScene ? dotEffect(saved, fitted !== undefined && state.dopamine_gain === fitted ? 'dopamine' : 'wiring') : null
  const contact = !!result && frame >= result.pre_frames
  const done = !!result && frame >= result.n_frames - 1
  const songFrame = result && result.song_onset_ms !== null
    ? result.pre_frames + Math.round(result.song_onset_ms / result.frame_ms) : null
  const sang = !!result && result.yes === 1 && songFrame !== null && frame >= songFrame
  const setup = knobs ? meetingSetup(cues, state, knobs) : null
  // Round 14: a fixed-height card. Every line below is always rendered, one line each, whatever the settings; the
  // setup and details open in a popover, so changing a setting never changes the card's size.
  const answer = !result ? <span className="muted">Press Meet to see activity.</span>
    : result.already_singing ? <span className="muted">Already singing before touch (not scored)</span>
      : sang ? <span className="yes">Yes: he sings (+{result.song_onset_ms} ms)</span>
        : done ? <span className="no">No song this time</span>
          : <span className="muted">{contact ? 'deciding…' : 'not touching yet'}</span>
  const shown = row ?? quick
  return (
    <div className="panel verdict-card">
      <div className="mh">
        <span className="code">RESULT</span>
        <h3 className="mt">This meeting</h3>
        <PanelHelp panel="verdict" extra={row ? { 'Saved rate': [{ result: row.file }] } : undefined} />
        <span className="ms">yes rate · this state</span>
      </div>
      <div className="v line">{answer}</div>
      <div className="rate">
        <span className="big">{shown ? pct(shown.yes) : '–'}</span>{' '}
        <span className="muted small">{shown ? `(${pct(shown.ci_low)}–${pct(shown.ci_high)})` : ''}</span>
        <div className="small two-lines">{row ? `Chance he courts ${name} over many meetings`
          : quick ? `Live quick rate, ${quick.n} meetings` : 'No saved rate for this brain state.'}</div>
      </div>
      <div className={`tiny warn line dot-line${dotScene ? '' : ' off'}`} aria-hidden={!dotScene}>
        Model error: the moving target lowers song{dotScene && <PanelHelp panel="dotError" />}</div>
      <PopButton label="Setup & details" title={`This meeting with ${name}`}>
        {setup && <p className="small">{setup.sentence}</p>}
        {setup && <table className="setup"><tbody>
          {setup.rows.map((r, i) => (
            <tr key={i}><th>{r.label}</th><td>{r.value}</td><td className={r.standard ? 'std' : 'chg'}>{r.standard ? 'standard' : 'changed'}</td></tr>
          ))}
        </tbody></table>}
        {result && <div className="tiny muted">{contact ? `decision centre ${sinceTouch(result, 'p1', frame)} spikes · song
          command ${sinceTouch(result, 'song_dn', frame)} since touch` : `seed ${result.seed}`}</div>}
        {row && <div className="tiny muted">{row.n} saved meetings, 95% interval · {row.file}</div>}
        {!row && !quick && knobs && <button className="btn ghost" style={{ marginTop: 4 }} disabled={quickBusy || engine !== 'ready'}
          onClick={quickRate}>{quickBusy ? `Running ${knobs.quickrate_taps} taps…` : `Quick rate (${knobs.quickrate_taps} taps)`}</button>}
        {quickError && <div className="small no">Quick rate failed: {quickError}</div>}
        {dotScene && <div className="tiny warn">Moving target: the model sings less, unlike real flies (see the
          "?" on the model-error line){dot ? `; saved held-out runs, virgin female: ${pct(dot.empty)} without it, ${pct(dot.dot)} with it` : ''}.</div>}
      </PopButton>
    </div>
  )
}
