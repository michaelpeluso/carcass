// The caption under the brain, written from the run's own group series (DEC-047; "no scripted narration"): the first
// spike after touch of each downstream group, in time order, and the outcome from the server's readout. It never
// ranks the go relay against the brake relay.
import { ROLES, type GroupId } from './sources'
import type { EncounterResult } from './types'

export const DOWNSTREAM: GroupId[] = ['vab3', 'mal', 'p1', 'song_dn']

export interface Tick { group: string; ms: number; frame: number }

/** First frame at or after touch where each downstream group spikes, in time order (ties keep DOWNSTREAM order). */
export function firstSpikes(result: EncounterResult): Tick[] {
  const out: Tick[] = []
  for (const g of DOWNSTREAM) {
    const s = result.groups[g] ?? []
    for (let f = result.pre_frames; f < s.length; f++) {
      if (s[f] > 0) { out.push({ group: g, frame: f, ms: (f - result.pre_frames) * result.frame_ms }); break }
    }
  }
  return out.sort((a, b) => a.frame - b.frame)
}

const name = (g: string) => {
  const r = ROLES[g as GroupId]
  return r ? `${r.plain.toLowerCase()} (${r.sci.split(' · ')[0]})` : g
}

export function buildCaption(result: EncounterResult, frame: number): { text: string; ticks: Tick[] } {
  const ticks = firstSpikes(result)
  if (frame < result.pre_frames) return { text: 'Approaching, and nothing touches him yet.', ticks }
  const done = frame >= result.n_frames - 1
  const sofar = ticks.filter((t) => t.frame <= frame)
  const parts: string[] = []
  if (sofar.length) {
    parts.push(`The first group to fire after touch is the ${name(sofar[0].group)}, at +${sofar[0].ms} ms.`)
    if (sofar.length > 1) parts.push(`Then ${sofar.slice(1).map((t) => `${name(t.group)} +${t.ms} ms`).join(', ')}.`)
  } else if (done) {
    parts.push('No study group downstream of the senses fired after touch.')
  } else {
    parts.push(`Touching her for ${(frame - result.pre_frames) * result.frame_ms} ms, and nothing downstream has fired yet.`)
  }
  const p1 = ticks.some((t) => t.group === 'p1')
  if (done) {
    if (!p1) parts.push('Nothing reached the decision centre (P1).')
    if (result.already_singing) parts.push('He was already singing before touch, so this meeting is not scored.')
    else if (result.yes === 1) parts.push(`His song command neurons fired ${result.song_onset_ms} ms after touch, so this is a yes.`)
    else parts.push('His song command neurons never fired, so this is a no.')
  }
  return { text: parts.join(' '), ticks }
}
