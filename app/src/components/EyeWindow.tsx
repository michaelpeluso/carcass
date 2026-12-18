// "His eyes": two tabs (rounds 12-13). "Illustration" (HisView: one generated scene with a fly, as two compound-eye
// mosaics, moving with the playback). "Model input" is what the model saw: both compound eyes, each ommatidium drawn
// at its centre with the brightness flyvis's hexagonal eye sampled from the scene (scripts/app/export_eye.py), in step
// with the encounter (DEC-046 scenes, DEC-047).
import { useEffect, useRef, useState } from 'react'
import Module from './Module'
import { Segmented } from './controls'
import { useApp } from '../store'
import { eyeFrameFor } from '../playback'
import type { EncounterResult } from '../types'
import { usePalette } from '../theme'
import HisView from './HisView'

export interface EyeView {
  scene: string
  frame_ms: number
  background: number
  x: number[]
  y: number[]
  width_px: number
  eyes: Record<'left' | 'right', number[][]>
  motion: { u: number[]; v: number[]; left: number[][]; right: number[][] } | null
}

/** Centre spacing of the ommatidia in monitor px (13 for flyvis's HexEye), measured from the view itself. */
export function spacingOf(view: Pick<EyeView, 'x' | 'y'>): number {
  let d = Infinity
  for (let i = 1; i < view.x.length; i++) d = Math.min(d, Math.hypot(view.x[i] - view.x[0], view.y[i] - view.y[0]))
  return Number.isFinite(d) ? d : 1
}

/** Canvas x of an ommatidium. Each eye's monitor has +x toward the fly's front (flyvis HexEye, as rendered by
 *  scripts/vision/flyvis_scene.py: a target at larger azimuth, further back, sits at smaller x). We look over his
 *  shoulders, left canvas left and right canvas right, so his front belongs at the inner edges: the left eye keeps x
 *  (front at its right edge) and the right eye is mirrored (front at its left edge). Before 2026-11-29 the left eye was
 *  the mirrored one, which put his front at the outer edges and made a dot on his right drift inward. */
export function screenX(side: 'left' | 'right', x: number, width: number): number {
  return side === 'right' ? width - x : x
}

function drawEye(canvas: HTMLCanvasElement | null, view: EyeView, side: 'left' | 'right', f: number | null,
  background: string) {
  if (!canvas) return
  const ctx = canvas.getContext('2d')
  if (!ctx) return
  const s = canvas.width / view.width_px
  ctx.fillStyle = background
  ctx.fillRect(0, 0, canvas.width, canvas.height)
  const values = f === null ? null : view.eyes[side][f]
  // Each ommatidium fills its hexagonal cell: a disc of the cell's circumradius (spacing / sqrt 3) leaves no gaps, so a
  // uniform scene draws uniform. Smaller dots on a dark ground made the empty scene look striped (the gaps between hex
  // rows), which was not in the data.
  const r = Math.max(1.5, (spacingOf(view) / Math.sqrt(3)) * s)
  for (let i = 0; i < view.x.length; i++) {
    const v = values ? values[i] : view.background
    const g = Math.round(40 + 200 * Math.max(0, Math.min(1, v)))
    ctx.fillStyle = `rgb(${g},${g},${Math.round(g * 1.04)})`
    ctx.beginPath()
    const x = screenX(side, view.x[i] * s, canvas.width)
    ctx.arc(x, view.y[i] * s, r, 0, Math.PI * 2)
    ctx.fill()
  }
}

// Scene names (round 13: clearer, more formal): buttons here, phrases in the meeting setup and the header.
export const SCENE_SHORT: Record<string, string> = { empty: 'Static', dot_right: 'Right', dot_left: 'Left', loom: 'Loom' }
/** Short scene words for the plate's subheader (round 14). */
export const SCENE_SUB: Record<string, string> = { empty: 'static', dot_right: 'target, right', dot_left: 'target, left', loom: 'looming' }
export const SCENE_PHRASE: Record<string, string> = {
  empty: 'a static scene', dot_right: 'a moving target on his right',
  dot_left: 'a moving target on his left', loom: 'a looming disc'
}

/** The scene he sees: none (as the pheromone runs), an empty still scene, the moving dot either side, or a loom. */
function ScenePicker() {
  const { knobs, state, setState, autoRerun, scheduleRerun } = useApp()
  const scene = knobs?.state.find((k) => k.id === 'scene')
  if (!scene) return null
  return (
    <Segmented label="What he sees" className="fit" value={state.scene ?? null}
      options={(scene.values as (string | null)[]).map((v) => [v, v === null ? 'No input' : SCENE_SHORT[v] ?? v])}
      onChange={(v) => { setState({ scene: v }); if (autoRerun) scheduleRerun() }} />
  )
}

export default function EyeWindow({ scene, result, frame }: {
  scene: string | null | undefined;
  result: EncounterResult | null; frame: number
}) {
  const [tab, setTab] = useState<'his' | 'model'>('his')   // the illustration first
  const [view, setView] = useState<EyeView | null>(null)
  const imaging = usePalette().imaging
  const left = useRef<HTMLCanvasElement>(null)
  const right = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    setView(null)
    if (!scene) return
    fetch(`/api/eye/${scene}`).then((r) => (r.ok ? r.json() : null)).then(setView).catch(() => setView(null))
  }, [scene])
  const f = view && result ? eyeFrameFor(frame, result.pre_frames, result.frame_ms, view.frame_ms,
    view.eyes.right.length) : null
  useEffect(() => {
    if (!view || tab !== 'model') return
    drawEye(left.current, view, 'left', f, imaging)
    drawEye(right.current, view, 'right', f, imaging)
  }, [view, f, imaging, tab])
  const tabs = (
    <Segmented label="Which view" value={tab} onChange={setTab}
      options={[['model', 'Model input'], ['his', 'Illustration']]} />
  )
  return (
    <Module id="eye-card" code="IN·2" title="His eyes"
      sub={`flyvis · ${scene ? SCENE_SUB[scene] ?? scene : 'no input'}`} help="eye">
      <ScenePicker />
      {tabs}
      {tab === 'his' ? <>
        <HisView scene={scene} frame={frame} pre={result?.pre_frames ?? 0} n={result?.n_frames ?? 0} ground={imaging} />
      </> : !scene ? <>
        <div className="small muted" style={{ marginTop: 6 }}>No visual scene passed into the model.</div>
      </> : <>
        <div className="eyes">
          <figure><canvas ref={left} width={170} height={170} aria-label="left eye (model input)" /></figure>
          <figure><canvas ref={right} width={170} height={170} aria-label="right eye (model input)" /></figure>
        </div>
      </>}
    </Module>
  )
}
