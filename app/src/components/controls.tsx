// Round-10 controls that never change size (plans/2026-11-28-round10-plan.md): a slider whose ticks are the ledger's
// levels (it can only land on one), segmented buttons and toggle chips. They offer the same values /api/knobs gives;
// nothing here adds a number.
import { useRef } from 'react'

type V = number | null

/** Snaps to one of `values` (index-spaced ticks; the text shows the exact value). Keys: arrows step, Home/End jump. */
export function TickSlider({ label, values, value, onChange, format, fitted, colour }: { label: string; values: V[];
  value: V; onChange: (v: V) => void; format: (v: V) => string; fitted?: number; colour?: string }) {
  const track = useRef<HTMLDivElement>(null)
  const at = Math.max(0, values.findIndex((v) => v === value))
  const pos = (i: number) => (values.length > 1 ? (100 * i) / (values.length - 1) : 0)
  const pick = (i: number) => { const j = Math.max(0, Math.min(values.length - 1, i)); if (j !== at) onChange(values[j]) }
  const fromX = (clientX: number) => {
    const r = track.current?.getBoundingClientRect()
    if (!r || r.width === 0) return
    pick(Math.round(((clientX - r.left) / r.width) * (values.length - 1)))
  }
  return (
    <div className="ctl">
      <label style={colour ? { color: colour } : undefined}>{label}</label>
      <div className="ticks" ref={track} role="slider" tabIndex={0} aria-label={label} aria-valuemin={0}
        aria-valuemax={values.length - 1} aria-valuenow={at} aria-valuetext={format(values[at])}
        onPointerDown={(e) => { e.currentTarget.setPointerCapture?.(e.pointerId); fromX(e.clientX) }}
        onPointerMove={(e) => { if (e.buttons) fromX(e.clientX) }}
        onKeyDown={(e) => {
          const step = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 }[e.key]
          if (step) { e.preventDefault(); pick(at + step) }
          else if (e.key === 'Home') { e.preventDefault(); pick(0) }
          else if (e.key === 'End') { e.preventDefault(); pick(values.length - 1) }
        }}>
        {values.map((v, i) => (
          <i key={String(v)} className={fitted !== undefined && v === fitted ? 'fit' : undefined}
            style={{ left: `${pos(i)}%` }} onClick={(e) => { e.stopPropagation(); pick(i) }} />
        ))}
        <b style={{ left: `${pos(at)}%` }} />
      </div>
      <span className="val">{format(values[at])}</span>
    </div>
  )
}

/** A row of mutually exclusive options, each the same width. */
export function Segmented<T extends string | number | null>({ label, options, value, onChange, className }: { label: string;
  options: [T, string][]; value: T; onChange: (v: T) => void; className?: string }) {
  return (
    <span className={`seg${className ? ` ${className}` : ''}`} role="radiogroup" aria-label={label}>
      {options.map(([v, text]) => (
        <button type="button" key={String(v)} role="radio" aria-checked={v === value} className={v === value ? 'on' : undefined}
          onClick={() => { if (v !== value) onChange(v) }}>{text}</button>
      ))}
    </span>
  )
}

/** On/off chips (the cuts); a chip never changes size when pressed. */
export function Toggles({ items, onToggle }: { items: [string, string, boolean][]; onToggle: (id: string) => void }) {
  return (
    <span className="tog">
      {items.map(([id, text, on]) => (
        <button type="button" key={id} aria-pressed={on} className={on ? 'on' : undefined} onClick={() => onToggle(id)}>{text}</button>
      ))}
    </span>
  )
}
