import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { cleanup, render } from '@testing-library/react'
import BrainStage from './BrainStage'

const observed: Element[] = []
class RecordingResizeObserver {
  cb: (e: { contentRect: { width: number; height: number } }[]) => void
  constructor(cb: (e: { contentRect: { width: number; height: number } }[]) => void) { this.cb = cb }
  observe(el: Element) { observed.push(el); this.cb([{ contentRect: { width: 900, height: 700 } }]) }
  disconnect() {}
}
beforeEach(() => { observed.length = 0; vi.stubGlobal('ResizeObserver', RecordingResizeObserver) })
afterEach(() => { cleanup(); vi.unstubAllGlobals() })

test('the hero re-measures when the phone or the verdict changes size (not only on the next render)', () => {
  render(<BrainStage layout={null} result={null} frame={0} phone={<div>phone</div>} verdict={<div>verdict</div>} />)
  const classes = observed.map((e) => e.className)
  expect(classes).toContain('hero-phone')
  expect(classes).toContain('hero-verdict')
})
