// "Where the limits sit": the model's pipeline from a partner's cues to the song neurons, as in the report's pipeline
// figure, with a numbered marker for each group of limitations on the Limitations page (the number is the group's
// position in LIMIT_GROUPS) and the route that reaches song without P1 drawn dashed. Markers scroll to their group.
// Colours come only from CSS classes on theme variables, so the drawing follows the light and dark themes.
import type { KeyboardEvent } from 'react'
import { LIMIT_GROUPS } from '../limitations'

/** One marker per group drawn on the pipeline; the experiments group concerns method and has none. */
export const MAP_MARKERS: { group: string; x: number; y: number }[] = [
  { group: 'wiring', x: 345, y: 92 },
  { group: 'neuromod', x: 500, y: 170 },
  { group: 'senses', x: 170, y: 85 },
  { group: 'readout', x: 730, y: 95 },
  { group: 'states', x: 680, y: 85 },
  { group: 'vision', x: 170, y: 230 },
]

const BOXES: { x: number; y: number; w: number; h: number; name: string; sub: string[]; hub?: boolean }[] = [
  { x: 10, y: 95, w: 120, h: 90, name: 'Her cues', sub: ['virgin, mated,', 'male'] },
  { x: 170, y: 85, w: 150, h: 110, name: 'Sensory neurons', sub: ['F cells, M cells,', 'Gr32a, Or67d'] },
  { x: 370, y: 50, w: 130, h: 60, name: 'Go relay', sub: ['vAB3, excites'] },
  { x: 370, y: 170, w: 130, h: 60, name: 'Brake relay', sub: ['mAL, inhibits'] },
  { x: 550, y: 85, w: 130, h: 110, name: 'P1 / pC1', sub: ['courtship hub'], hub: true },
  { x: 730, y: 95, w: 150, h: 90, name: 'Song neurons', sub: ['pIP10, pMP2'] },
  { x: 170, y: 230, w: 150, h: 58, name: 'Eyes', sub: ['motion pathways'] },
]

const go = (group: string) => document.getElementById(`lg-${group}`)?.scrollIntoView?.({ block: 'start' })

export default function LimitsMap({ shown }: { shown: ReadonlySet<string> }) {
  const n = (group: string) => LIMIT_GROUPS.findIndex(([g]) => g === group) + 1
  const head = (group: string) => LIMIT_GROUPS.find(([g]) => g === group)?.[1] ?? group
  const onKey = (group: string) => (e: KeyboardEvent) => {
    if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(group) }
  }
  return (
    <figure className="limits-fig">
      <svg viewBox="0 0 900 300" className="limits-map" role="img" aria-label="where the limitations sit in the model">
        <defs>
          <marker id="lm-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
            <path d="M0,0 L10,5 L0,10 z" className="lm-head" />
          </marker>
        </defs>
        <path className="lm-bypass" d="M245,85 V28 H805 V95" markerEnd="url(#lm-arrow)" />
        <text className="lm-note lm-bypass-label" x={525} y={21} textAnchor="middle">song without P1 (open problem)</text>
        <path className="lm-edge" d="M130,140 H168" markerEnd="url(#lm-arrow)" />
        <path className="lm-edge" d="M320,118 L368,82" markerEnd="url(#lm-arrow)" />
        <path className="lm-edge" d="M320,162 L368,198" markerEnd="url(#lm-arrow)" />
        <path className="lm-edge" d="M500,80 L548,112" markerEnd="url(#lm-arrow)" />
        <path className="lm-edge" d="M500,200 L547,167" />
        <path className="lm-edge" d="M541,159 L553,175" />
        <path className="lm-edge" d="M680,140 H728" markerEnd="url(#lm-arrow)" />
        <path className="lm-link" d="M615,195 V259 H322" />
        <text className="lm-note" x={470} y={252} textAnchor="middle">P1 → TuTuA → LC10a</text>
        {BOXES.map((b) => (
          <g key={b.name} className={`lm-box${b.hub ? ' hub' : ''}`}>
            <rect x={b.x} y={b.y} width={b.w} height={b.h} rx={4} />
            <text className="lm-name" x={b.x + b.w / 2} y={b.y + (b.h - 16 * b.sub.length) / 2 + 6} textAnchor="middle">{b.name}</text>
            {b.sub.map((s, i) => (
              <text key={s} className="lm-sub" x={b.x + b.w / 2} y={b.y + (b.h - 16 * b.sub.length) / 2 + 24 + 15 * i}
                textAnchor="middle">{s}</text>))}
          </g>
        ))}
        {MAP_MARKERS.map(({ group, x, y }) => {
          const on = shown.has(group)
          return (
            <g key={group} className={`mk${on ? '' : ' off'}`} data-group={group} role="link" tabIndex={on ? 0 : -1}
              aria-label={`group ${n(group)}: ${head(group)}`} aria-disabled={!on}
              onClick={on ? () => go(group) : undefined} onKeyDown={on ? onKey(group) : undefined}>
              <circle cx={x} cy={y} r={11} />
              <text x={x} y={y + 4} textAnchor="middle">{n(group)}</text>
            </g>
          )
        })}
      </svg>
      <figcaption className="small muted">Numbers mark the groups below. The last group, experiments and measures,
        concerns how effects are tested rather than a part of the model.</figcaption>
    </figure>
  )
}
