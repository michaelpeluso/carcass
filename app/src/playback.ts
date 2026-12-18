import type { EncounterResult } from './types'

/** The frame shown after `elapsedMs` of wall time at `speed` (model ms per wall ms), clamped to the tap. */
export function frameAt(elapsedMs: number, speed: number, frameMs: number, nFrames: number): number {
  const f = Math.floor((Math.max(0, elapsedMs) * speed) / frameMs)
  return Math.min(nFrames - 1, Math.max(0, f))
}

// The server sends non-zero counts in frame order; offsets[f] .. offsets[f + 1] are frame f's entries.
const offsetsCache = new WeakMap<EncounterResult, number[]>()

function offsets(result: EncounterResult): number[] {
  let o = offsetsCache.get(result)
  if (o) return o
  const frames = result.frames.frame
  const last = frames.length ? frames[frames.length - 1] : -1
  o = new Array(last + 2).fill(frames.length)
  for (let i = frames.length - 1; i >= 0; i--) o[frames[i]] = i
  for (let f = last; f >= 0; f--) if (o[f] > o[f + 1]) o[f] = o[f + 1]
  offsetsCache.set(result, o)
  return o
}

/** Where the tap is at a frame, in ms from contact (negative during the approach). */
export function phaseLabel(result: EncounterResult, frame: number): string {
  const ms = (frame - result.pre_frames) * result.frame_ms
  return `${frame < result.pre_frames ? 'approach' : 'contact'} ${ms} ms`
}

/** Spike counts by model neuron index in one frame. */
export function frameActivity(result: EncounterResult, frame: number): Map<number, number> {
  const o = offsets(result)
  const out = new Map<number, number>()
  if (frame < 0 || frame + 1 >= o.length) return out
  for (let i = o[frame]; i < o[frame + 1]; i++) out.set(result.frames.neuron[i], result.frames.count[i])
  return out
}

/** The scene frame shown at an encounter frame: null during the approach (the scene is empty then, C15), then the
 * scene's own frames across the contact window. */
export function eyeFrameFor(frame: number, preFrames: number, frameMs: number, eyeFrameMs: number,
  nEyeFrames: number): number | null {
  if (frame < preFrames) return null
  return Math.min(nEyeFrames - 1, Math.floor(((frame - preFrames) * frameMs) / eyeFrameMs))
}
