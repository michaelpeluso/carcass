// The caption and timeline at the foot of the stage (round 9; round 11 folds the caption): the step and one line (the
// group counts in this frame), with the caption written from this run's spikes (caption.ts) in a popover that opens
// above it, so nothing covers the nerve cord; the timeline with a tick at each group's first spike after touch; the
// playback.
import { useState } from 'react'
import { buildCaption } from '../caption'
import { ROLES, type GroupId } from '../sources'
import { useApp } from '../store'
import { usePalette } from '../theme'
import type { EncounterResult } from '../types'
import PanelHelp from './PanelHelp'
import { PlaybackControls } from './Panels'

const ORDER: GroupId[] = ['f_cells_fore', 'm_cells_fore', 'gr32a_grn', 'or67d_orn', 'vab3', 'mal', 'p1', 'song_dn']

export default function CaptionBar({ result, frame }: { result: EncounterResult | null; frame: number }) {
  const palette = usePalette()
  const setPlayback = useApp((s) => s.setPlayback)
  const [open, setOpen] = useState(false)
  const cap = result ? buildCaption(result, frame) : null
  const n = result?.n_frames ?? 1
  const step = !result ? 'Ready' : frame < result.pre_frames ? 'Approaching'
    : frame >= n - 1 ? 'Result' : `+${(frame - result.pre_frames) * result.frame_ms} ms after touch`
  const counts = result ? ORDER.filter((g) => (result.groups[g]?.[frame] ?? 0) > 0)
    .map((g) => `${ROLES[g].plain} ${result.groups[g][frame]}`).join(' · ') : ''
  const at = (f: number) => `${(100 * f) / Math.max(1, n - 1)}%`
  const seek = (e: React.PointerEvent<HTMLDivElement>) => {
    const b = e.currentTarget.getBoundingClientRect()
    const x = Math.max(0, Math.min(1, (e.clientX - b.left) / b.width))
    setPlayback({ frame: Math.round(x * (n - 1)), playing: false })
  }
  return (
    <div className="caption-bar">
      <div className="caption">
        <span className="step">{step}<PanelHelp panel="caption" />
          {cap && <button type="button" className="cap-more" aria-expanded={open} onClick={() => setOpen(!open)}>
            {open ? 'Hide the story ▴' : 'Read the story ▾'}</button>}</span>
        {result && <span className="counts">{counts || 'no group spikes in this frame'}</span>}
        {cap && open && <div className="cap-pop" role="dialog" aria-label="what happened in this meeting">
          <button type="button" className="x" aria-label="close" onClick={() => setOpen(false)}>×</button>{cap.text}</div>}
      </div>
      <div className="timeline">
        {result && (
          <div className="tl-seq small">
            <span className={frame >= result.pre_frames ? 'on' : ''}>Touch 0 ms</span>
            {cap?.ticks.map((t) => (
              <span key={t.group} className={frame >= t.frame ? 'on' : ''}> → <i style={{ background: palette.groups[t.group] }} />
                {ROLES[t.group as GroupId].plain} +{t.ms} ms</span>
            ))}
            {result.yes === 0 && <span className="no"> → no song</span>}
          </div>
        )}
        {/* round 14: the track scrubs by click or drag (pointer capture keeps the drag on the track, so it never
            turns the brain behind it); arrow keys step a frame */}
        <div className="tl-track" role="slider" tabIndex={0} aria-label="playback position" aria-valuemin={0}
          aria-valuemax={n - 1} aria-valuenow={frame}
          onPointerDown={(e) => {
            if (!result) return
            e.stopPropagation()
            e.currentTarget.setPointerCapture(e.pointerId)
            seek(e)
          }}
          onPointerMove={(e) => { if (result && e.currentTarget.hasPointerCapture(e.pointerId)) seek(e) }}
          onKeyDown={(e) => {
            if (!result) return
            const step = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0
            if (step) { e.preventDefault(); setPlayback({ frame: Math.max(0, Math.min(n - 1, frame + step)), playing: false }) }
          }}>
          <div className="tl-fill" style={{ width: at(frame) }} />
          {result && <span className="tl-tick" style={{ left: at(result.pre_frames), background: '#c2456b' }} />}
          {cap?.ticks.map((t) => <span key={t.group} className="tl-tick" style={{ left: at(t.frame), background: palette.groups[t.group] }} />)}
          <span className="tl-head" style={{ left: at(frame) }} />
        </div>
        <PlaybackControls />
      </div>
    </div>
  )
}
