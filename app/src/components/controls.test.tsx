import { afterEach, expect, test, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { Segmented, TickSlider, Toggles } from './controls'

afterEach(cleanup)
const LEVELS = [null, 0, 0.111, 0.138, 0.222]
const fmt = (v: number | null) => (v === null ? 'off' : String(v))

test('TickSlider: one tick per level, the fitted tick marked, value as text', () => {
  const { container } = render(<TickSlider label="Dopamine" values={LEVELS} value={0.138} fitted={0.138} format={fmt}
    onChange={() => {}} />)
  const s = screen.getByRole('slider', { name: 'Dopamine' })
  expect(s.getAttribute('aria-valuetext')).toBe('0.138')
  expect(container.querySelectorAll('.ticks i')).toHaveLength(5)
  expect(container.querySelectorAll('.ticks i.fit')).toHaveLength(1)
})

test('TickSlider: arrow keys step to the neighbouring ledger level; Home and End jump to the ends', () => {
  const on = vi.fn()
  render(<TickSlider label="Dopamine" values={LEVELS} value={0.138} format={fmt} onChange={on} />)
  const s = screen.getByRole('slider')
  fireEvent.keyDown(s, { key: 'ArrowRight' }); expect(on).toHaveBeenLastCalledWith(0.222)
  fireEvent.keyDown(s, { key: 'ArrowLeft' }); expect(on).toHaveBeenLastCalledWith(0.111)
  fireEvent.keyDown(s, { key: 'Home' }); expect(on).toHaveBeenLastCalledWith(null)
  fireEvent.keyDown(s, { key: 'End' }); expect(on).toHaveBeenLastCalledWith(0.222)
})

test('TickSlider: clicking a tick picks that level, never a value between levels', () => {
  const on = vi.fn()
  const { container } = render(<TickSlider label="Cue" values={[null, 38, 81]} value={null} format={fmt} onChange={on} />)
  fireEvent.click(container.querySelectorAll('.ticks i')[2]); expect(on).toHaveBeenLastCalledWith(81)
})

test('Segmented: a radio group; clicking an option reports its value', () => {
  const on = vi.fn()
  render(<Segmented label="GABA" options={[[null, '1'], [0.8, '.8'], [1.25, '1.25']]} value={null} onChange={on} />)
  expect(screen.getByRole('radio', { name: '1' }).getAttribute('aria-checked')).toBe('true')
  fireEvent.click(screen.getByRole('radio', { name: '.8' })); expect(on).toHaveBeenLastCalledWith(0.8)
})

test('Toggles: each chip is a pressed/unpressed button', () => {
  const on = vi.fn()
  render(<Toggles items={[['p1', 'P1', true], ['mal', 'mAL', false]]} onToggle={on} />)
  expect(screen.getByRole('button', { name: 'P1' }).getAttribute('aria-pressed')).toBe('true')
  fireEvent.click(screen.getByRole('button', { name: 'mAL' })); expect(on).toHaveBeenLastCalledWith('mal')
})
