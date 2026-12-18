// The app's one hover box (DEC-055; docs/TODO.md item 14): every tip, from a glossary word to a chart point or a
// dashboard button, is pinned beside the pointer and follows it. It renders into the page body, fixed to the window,
// so no panel can clip it, and keyboard focus shows it under the element. The flow chart's tips use the same
// placement (tipPlace) and look (.flow-tip).
import { cloneElement, useState, type FocusEvent, type MouseEvent, type ReactElement, type ReactNode, type SVGProps } from 'react'
import { createPortal } from 'react-dom'
import { tipPlace } from './FlowChart'

export interface Point { x: number; y: number }

/** The box itself, at a point in the window. */
export function TipBox({ at, className, children }: { at: Point; className?: string; children: ReactNode }) {
  return createPortal(
    <div className={`flow-tip${className ? ` ${className}` : ''}`} role="tooltip" style={tipPlace(at)}>{children}</div>,
    document.body)
}

type Handlers = {
  onMouseMove?: (e: MouseEvent<Element>) => void; onMouseLeave?: (e: MouseEvent<Element>) => void
  onFocus?: (e: FocusEvent<Element>) => void; onBlur?: (e: FocusEvent<Element>) => void
}

/** Gives its one child (an HTML or SVG element) a hover box holding `tip`; the child's own handlers still run. */
export function HoverTip({ tip, className, children }: { tip: ReactNode; className?: string; children: ReactElement<Handlers> }) {
  const [at, setAt] = useState<Point | null>(null)
  const own = children.props
  const child = cloneElement(children, {
    onMouseMove: (e: MouseEvent<Element>) => { own.onMouseMove?.(e); setAt({ x: e.clientX, y: e.clientY }) },
    onMouseLeave: (e: MouseEvent<Element>) => { own.onMouseLeave?.(e); setAt(null) },
    onFocus: (e: FocusEvent<Element>) => {
      own.onFocus?.(e)
      const r = e.currentTarget.getBoundingClientRect()
      setAt({ x: r.left, y: r.bottom })
    },
    onBlur: (e: FocusEvent<Element>) => { own.onBlur?.(e); setAt(null) },
  })
  return <>{child}{at && tip !== '' && tip != null && <TipBox at={at} className={className}>{tip}</TipBox>}</>
}

/** A chart group with a hover box: the drawing's replacement for an SVG <title>. */
export function TipG({ tip, children, ...rest }: SVGProps<SVGGElement> & { tip: ReactNode }) {
  return <HoverTip tip={tip}><g {...rest}>{children}</g></HoverTip>
}
