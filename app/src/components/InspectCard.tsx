// The card for a clicked neuron (DEC-047, round 9): what MaleCNS records about it, how often it spiked in this run, and
// a role sentence only for the study's own groups (checked claims in sources.ts). Any other neuron gets its superclass
// in plain words and no role. Try it (P1 and mAL, the brain groups with a documented cut) shows the saved rates with
// and without the cut, and can re-run the meeting live with that cut set in "Change his brain".
import { useEffect, useMemo, useState } from 'react'
import * as api from '../api'
import { profileFor } from '../profiles'
import { lesionRows } from '../savedLookup'
import { ROLES, SUPERCLASS, TRANSMITTER, type GroupId } from '../sources'
import { useApp } from '../store'
import type { EncounterResult, Layout, Neuron } from '../types'
import PanelHelp from './PanelHelp'

const SIDE: Record<string, string> = { L: 'left', R: 'right', M: 'midline' }
const pct = (v: number | null) => (v === null ? '-' : `${Math.round(100 * v)}%`)

export function groupOf(layout: Layout | null, idx: number): GroupId | null {
  if (!layout) return null
  for (const [g, members] of Object.entries(layout.groups)) if (members.includes(idx) && g in ROLES) return g as GroupId
  return null
}

export function spikesOf(result: EncounterResult | null, idx: number): number {
  if (!result) return 0
  let n = 0
  const { neuron, count } = result.frames
  for (let i = 0; i < neuron.length; i++) if (neuron[i] === idx) n += count[i]
  return n
}

export default function InspectCard({ idx, layout, onClose }: { idx: number; layout: Layout | null; onClose: () => void }) {
  const { result, saved, cues, setState, meet, engine } = useApp()
  const [n, setN] = useState<Neuron | null>(null)
  const [err, setErr] = useState<string | null>(null)
  useEffect(() => {
    let live = true
    setN(null); setErr(null)
    api.getNeuron(idx).then((v) => { if (live) setN(v) }).catch((e) => { if (live) setErr(String(e)) })
    return () => { live = false }
  }, [idx])
  const g = groupOf(layout, idx)
  const role = g ? ROLES[g] : null
  const members = g && layout ? layout.groups[g].length : 0
  const spikes = useMemo(() => spikesOf(result, idx), [result, idx])
  const profile = profileFor(cues)
  const rows = role?.lesion ? lesionRows(saved, profile.key, role.lesion) : null
  const lesionId = role?.lesion?.replace('lesion:', '') ?? null
  return (
    <div className="panel inspect-card" role="dialog" aria-label="neuron card">
      <h3>{role ? role.plain : n?.type ? `A ${n.type} neuron` : 'An unnamed neuron'}
        <PanelHelp panel="inspect" /><button type="button" className="x" aria-label="close" onClick={onClose}>✕</button></h3>
      {err && <div className="small no">{err}</div>}
      {role && (
        <>
          <div className="sci">{n?.type ?? role.sci} · one of {members} in this group</div>
          <div className="role small">{role.sentence}</div>
        </>
      )}
      {!role && n && (
        <div className="role small">{SUPERCLASS[n.superclass ?? ''] ? `${SUPERCLASS[n.superclass ?? '']} ` : ''}Its part in
          courtship is not part of this study, so no role is claimed.</div>
      )}
      {n && (
        <table className="ncard-table small">
          <tbody>
            <tr><td>Type</td><td>{n.type ?? '—'} <span className="sci">{n.instance ?? ''}</span></td></tr>
            <tr><td>Kind</td><td>{n.superclass ? n.superclass.replace(/_/g, ' ') : '—'}</td></tr>
            <tr><td>Side</td><td>{SIDE[n.somaSide ?? ''] ?? '—'}</td></tr>
            <tr><td>Releases</td><td>{n.consensus_nt ? `${TRANSMITTER[n.consensus_nt] ?? n.consensus_nt} (predicted)` : '—'}</td></tr>
            {n.fruDsx && <tr><td>Sex genes</td><td>{n.fruDsx.replace(/_/g, ' ')} <span className="tiny muted">(fruitless /
              doublesex: markers of sex-specific circuits)</span></td></tr>}
            {n.synonyms && <tr><td>Also called</td><td className="tiny">{n.synonyms}</td></tr>}
            <tr><td>This meeting</td><td>{result ? (spikes ? `fired ${spikes} time${spikes > 1 ? 's' : ''}` : 'did not fire') : 'no run yet'}</td></tr>
            <tr><td>ID</td><td className="sci">MaleCNS body {n.bodyId}</td></tr>
          </tbody>
        </table>
      )}
      {role && !role.lesion && <div className="try tiny muted">No documented cut for this group in the model, so there is
        nothing to try here.</div>}
      {role?.lesion && (
        <div className="try small">
          <b>Try it by cutting this group's outputs</b>
          {rows?.base && rows.cut ? (
            <div>Chance he courts {profile.name}: <b>{pct(rows.base.yes)}</b> → <b>{pct(rows.cut.yes)}</b> with the
              {' '}{role.plain.toLowerCase()} output cut
              <div className="tiny muted">saved runs in the fitted dopamine state, n = {rows.base.n} and {rows.cut.n}; 95% intervals
                {' '}{pct(rows.base.ci_low)}–{pct(rows.base.ci_high)} and {pct(rows.cut.ci_low)}–{pct(rows.cut.ci_high)} ·
                {' '}{rows.cut.file}</div>
            </div>
          ) : <div className="tiny muted">No saved lesion run for {profile.name} in this state.</div>}
          <button type="button" className="btn ghost" disabled={engine !== 'ready'}
            onClick={() => { if (lesionId) { setState({ lesions: [lesionId] }); meet() } }}>Run it live</button>
        </div>
      )}
    </div>
  )
}
