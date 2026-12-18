// The core of the round-10 dashboard (plans/2026-11-28-round10-plan.md; round-9 parts, DEC-047): one field, no
// divider. The whole brain fills it; the phone (with the fly picker and Meet under it) sits at its left, scaled to the core's
// height; the flow chart is a column at its right with leaders to each group's real soma centroids, and this
// meeting's card sits at the foot of that column (round 14; under the phone when there is no flow chart); the brain is
// centred between them so the chart never covers it. Title top-left, Inspect top-right, caption and timeline at the
// foot. Nothing here is computed about the model.
import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { groupCentroids } from '../centroids'
import { brainDistance, coreGeometry } from '../layout10'
import type { EncounterResult, Layout } from '../types'
import Brain3D, { type ScreenPoints } from './Brain3D'
import FlowChart from './FlowChart'
import InspectCard, { groupOf } from './InspectCard'
import PanelHelp from './PanelHelp'
import { usePalette } from '../theme'

const FLOW_MIN_H = 400   // the least height the flow chart's eight rows and four headings need

const TX_SHORT: Record<string, string> = { acetylcholine: 'ACh', gaba: 'GABA', glutamate: 'Glu', dopamine: 'DA',
  serotonin: '5-HT', octopamine: 'OA', histamine: 'His' }

/** The element's layout size (a CSS transform does not change it); `on` re-attaches when the element appears. */
function useSize(ref: React.RefObject<HTMLElement | null>, on: unknown = true): [number, number] {
  const [size, setSize] = useState<[number, number]>([0, 0])
  useEffect(() => {
    const el = ref.current
    if (!el || typeof ResizeObserver === 'undefined') return
    const ro = new ResizeObserver(([e]) => setSize([e.contentRect.width, e.contentRect.height]))
    ro.observe(el)
    return () => ro.disconnect()
  }, [ref, on])
  return size
}

/** Like useSize, for an element that moves between parents (the verdict card, round 14): a callback ref that
 * observes whichever element it is given. */
function useSizeOf(): [(el: HTMLElement | null) => void, number] {
  const [h, setH] = useState(0)
  const ro = useRef<ResizeObserver | null>(null)
  const ref = useCallback((el: HTMLElement | null) => {
    ro.current?.disconnect()
    if (!el || typeof ResizeObserver === 'undefined') return
    ro.current = new ResizeObserver(([e]) => setH(e.contentRect.height))
    ro.current.observe(el)
  }, [])
  return [ref, h]
}

export default function BrainStage({ layout, result, frame, phone: phoneNode, verdict, caption, showHero = true,
  showBrain = true }: { layout: Layout | null; result: EncounterResult | null; frame: number; phone?: ReactNode
  verdict?: ReactNode; caption?: ReactNode
  showHero?: boolean; showBrain?: boolean }) {
  const stage = useRef<HTMLDivElement>(null)
  const phoneBox = useRef<HTMLDivElement>(null)
  const [w, h] = useSize(stage)
  const palette = usePalette()
  // Natural (unscaled) sizes, observed so the scale follows any change in the phone or the verdict.
  const [pw, ph] = useSize(phoneBox, showHero)
  const heroOnly = showHero && !showBrain
  const flowShown = showBrain && w >= 560
  const [verdictBox, vh] = useSizeOf()
  const verdictH = vh || 165
  // round 14: the card sits under the flow chart when the chart keeps room for its rows above it; otherwise (short
  // stages, the dock layout) under the phone, as before
  const verdictRight = flowShown && h - verdictH - 18 >= FLOW_MIN_H
  const phone = { w: pw || 268, h: ph || 610 }
  const g = coreGeometry(w || 900, h || 700, phone, verdictRight ? 0 : verdictH)
  const flowH = verdictRight ? Math.max(200, h - verdictH - 18) : h
  // Round 14 (the leaders lagged a fast spin): the latest projection lives in a ref and the flow chart's
  // leaders are redrawn straight from Brain3D's frame (leaderSink), so the lines and the cloud move in the same
  // frame; React re-renders only when a group's point appears or disappears.
  const projRef = useRef<ScreenPoints | null>(null)
  const leaderSink = useRef<((p: ScreenPoints) => void) | null>(null)
  const [, setShape] = useState('')
  const onProject = useCallback((p: ScreenPoints) => {
    projRef.current = p
    leaderSink.current?.(p)
    setShape(Object.entries(p).map(([g, s]) => `${g}${s.L ? 'L' : ''}${s.R ? 'R' : ''}`).join())
  }, [])
  const centroids = useMemo(() => (layout ? groupCentroids(layout) : undefined), [layout])
  const counts = useMemo(() => {
    if (!layout) return undefined
    const placed: Record<string, number> = {}
    for (const gr of layout.group) if (gr) placed[gr] = (placed[gr] ?? 0) + 1
    return Object.fromEntries(Object.entries(layout.groups).map(([gr, m]) => [gr, { total: m.length, placed: placed[gr] ?? 0 }]))
  }, [layout])
  const [inspect, setInspect] = useState(false)
  const [picked, setPicked] = useState<number | null>(null)
  const onPick = useCallback((idx: number) => setPicked(idx), [])
  const rings = useMemo(() => {
    if (picked === null || !layout) return undefined
    const gr = groupOf(layout, picked)
    return gr ? layout.groups[gr] : [picked]
  }, [picked, layout])
  const placed = layout?.idx.length
  const left = showHero ? g.brainL : 14            // where the brain's area starts (phone screens show no hero)
  const chartX = flowShown ? g.chartX : w
  const centerX = left + (chartX - left) / 2
  const distance = brainDistance(h || 700, chartX - left)
  return (
    <div className={`stage${g.compact ? ' compact' : ''}`} ref={stage}>
      {showBrain && <>
        <div className="stage-canvas">
          <Brain3D layout={layout} result={result} frame={frame} height="100%" centroids={centroids} onProject={onProject}
            inspect={inspect} onPick={onPick} rings={inspect ? rings : undefined} centerX={w ? centerX : undefined}
            distance={w ? distance : undefined} transparent />
        </div>
        <div className="title-over" style={{ left }}>
          <div className="t">His Brain<PanelHelp panel="brain" /></div>
          <div className="s">{placed ? `${placed.toLocaleString()} neurons · MaleCNS v1.0` : 'Loading the brain…'}</div>
          <div className="tx-legend">{Object.entries(palette.transmitters).map(([k, c]) =>
            <span key={k}><i style={{ background: c }} />{TX_SHORT[k] ?? k}</span>)}</div>
        </div>
        <button type="button" className={`inspect-btn${inspect ? ' on' : ''}`} aria-pressed={inspect}
          style={{ left: Math.max(left + 10, chartX - 190) }}
          onClick={() => { setInspect(!inspect); setPicked(null) }}>◎ Inspect neurons: {inspect ? 'on' : 'off'}</button>
        {w > 0 && chartX < w && (
          <FlowChart result={result} frame={frame} projected={projRef.current} leaderSink={leaderSink} width={w}
            height={flowH} chartX={chartX}
            sensesAnchor={null} counts={counts} tight={flowH < 560} />
        )}
        <div className="caption-slot" style={{ left, right: w - chartX + 10 }}>{caption}</div>
        {inspect && picked !== null && (
          <div className="inspect-wrap" style={{ left: left + 10 }}>
            <InspectCard idx={picked} layout={layout} onClose={() => setPicked(null)} />
          </div>
        )}
      </>}
      {showHero && (
        <div className="hero" style={{ left: heroOnly ? (w - g.heroW) / 2 : g.heroX, top: g.heroTop, width: g.heroW }}>
          <div className="hero-phone" ref={phoneBox}
            style={{ transform: `scale(${g.scale})`, marginBottom: -(1 - g.scale) * phone.h }}>{phoneNode}</div>
          {!verdictRight && <div className="hero-verdict" ref={verdictBox}>{verdict}</div>}
        </div>
      )}
      {verdictRight && (
        <div className="hero-verdict flow-verdict" ref={verdictBox}
          style={{ left: chartX + 6, width: w - chartX - 14, bottom: 10 }}>{verdict}</div>
      )}
    </div>
  )
}
