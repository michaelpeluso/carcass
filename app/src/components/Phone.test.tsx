import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import Phone, { formatClock, swipeOf } from './Phone'
import { useApp } from '../store'
import { NAMED } from '../profiles'
import type { EncounterResult, Knobs } from '../types'

const knobs = {
  state: [],
  cues: [
    { id: 'f_cells_fore', label: '', ledger: 'courtship.f_cell_rate_hz', unit: 'Hz', levels: [38, 81] },
    { id: 'm_cells_fore', label: '', ledger: 'courtship.m_cell_rate_hz', unit: 'Hz', levels: [38, 81] },
    { id: 'gr32a_grn', label: '', ledger: 'courtship.gr32a_rate_sweep_hz', unit: 'Hz', levels: [3.75, 14.75] },
    { id: 'or67d_orn', label: '', ledger: 'courtship.cva_rate_sweep_hz', unit: 'Hz', levels: [10, 52.5] },
  ],
  quickrate_taps: 32,
} as unknown as Knobs

const result = (yes: number | null): EncounterResult => ({
  frames: { frame: [], neuron: [], count: [] }, frame_ms: 10, pre_frames: 50, n_frames: 100, groups: {},
  transmitters: {}, yes, already_singing: yes === null, song_onset_ms: yes === 1 ? 70 : null, p1_spikes: 63,
  song_spikes: yes === 1 ? 2 : 0, window_spikes: 0, seed: 0, manifest: 'x.json'
})

beforeEach(() => useApp.setState({ knobs, cues: { f_cells_fore: 81 }, ranCues: { f_cells_fore: 81 }, engine: 'ready' }))
afterEach(() => { cleanup(); useApp.getState().reset() })

test('› moves Vera → Olive and sets f_cells_fore + or67d_orn at top levels', () => {
  render(<Phone />)
  expect(screen.getByText('Vera', { selector: '.ph-name' })).toBeTruthy()
  fireEvent.click(screen.getByRole('button', { name: 'next profile' }))
  expect(useApp.getState().cues).toEqual({ f_cells_fore: 81, or67d_orn: 52.5 })
  expect(screen.getByText('Olive', { selector: '.ph-name' })).toBeTruthy()
})

test('‹ from Vera wraps to Milo', () => {
  render(<Phone />)
  fireEvent.click(screen.getByRole('button', { name: 'previous profile' }))
  expect(useApp.getState().cues).toEqual({ m_cells_fore: 81, gr32a_grn: 14.75, or67d_orn: 52.5 })
})

test('match banner only when yes === 1', () => {
  useApp.setState({ result: result(1), frame: 99 })
  render(<Phone />)
  expect(screen.getByRole('status').textContent).toMatch(/It's a match!.*70 ms/)
  cleanup()
  useApp.setState({ result: result(0), frame: 99 })
  render(<Phone />)
  expect(screen.getByRole('status').textContent).toMatch(/No song/)
  expect(screen.queryByText(/match/)).toBeNull()
  cleanup()
  useApp.setState({ result: result(null), frame: 99 })
  render(<Phone />)
  expect(screen.getByRole('status').textContent).not.toMatch(/match|No song/)
})

test('the swipe waits for the playback', () => {
  expect(swipeOf(1, 60, 57, 99, false)).toBe('match')
  expect(swipeOf(1, 55, 57, 99, false)).toBeNull()
  expect(swipeOf(0, 98, null, 99, false)).toBeNull()
  expect(swipeOf(0, 99, null, 99, false)).toBe('pass')
  expect(swipeOf(1, 99, 57, 99, true)).toBeNull()
})

test('Meet disabled when engine !== ready', () => {
  useApp.setState({ engine: 'offline' })
  render(<Phone />)
  expect((screen.getByRole('button', { name: /^Meet: run/ }) as HTMLButtonElement).disabled).toBe(true)
  cleanup()
  useApp.setState({ engine: 'building' })
  render(<Phone />)
  expect((screen.getByRole('button', { name: /^Meet: run/ }) as HTMLButtonElement).disabled).toBe(true)
})

test('the clock reads like a phone: hour without a leading zero, no AM/PM', () => {
  expect(formatClock(new Date(2026, 10, 29, 9, 5))).toBe('9:05')
  expect(formatClock(new Date(2026, 10, 29, 0, 41))).toBe('12:41')
  expect(formatClock(new Date(2026, 10, 29, 15, 30))).toBe('3:30')
})

test('LIKE or NOPE stamp only once the fly has decided; the star is shown but disabled', () => {
  render(<Phone />)
  expect(screen.queryByText('LIKE')).toBeNull()
  expect(screen.queryByText('NOPE')).toBeNull()
  expect((screen.getByRole('button', { name: /super like/ }) as HTMLButtonElement).disabled).toBe(true)
  expect(screen.queryByRole('button', { name: /boost/ })).toBeNull()
  cleanup()
  useApp.setState({ result: result(1), frame: 99 })
  render(<Phone />)
  expect(screen.getByText('LIKE')).toBeTruthy()
  cleanup()
  useApp.setState({ result: result(0), frame: 99 })
  render(<Phone />)
  expect(screen.getByText('NOPE')).toBeTruthy()
})

test('✕ and ♥ are guesses: they set and clear the guess without running a meeting', () => {
  const meet = vi.fn(async () => undefined)
  useApp.setState({ meet, guess: null })
  render(<Phone />)
  fireEvent.click(screen.getByRole('button', { name: /guess: he will court/ }))
  expect(useApp.getState().guess).toBe('like')
  fireEvent.click(screen.getByRole('button', { name: /guess: he will not court/ }))
  expect(useApp.getState().guess).toBe('nope')
  fireEvent.click(screen.getByRole('button', { name: /guess: he will not court/ }))
  expect(useApp.getState().guess).toBeNull()
  expect(meet).not.toHaveBeenCalled()
  fireEvent.click(screen.getByRole('button', { name: /^Meet: run/ }))
  expect(meet).toHaveBeenCalledTimes(1)
})

test('the fly\'s choice glows steadily and the guess is scored right or wrong', () => {
  useApp.setState({ result: result(1), frame: 99, guess: 'nope' })
  render(<Phone />)
  expect(screen.getByRole('button', { name: /guess: he will court/ }).className).toMatch(/chosen/)
  expect(screen.getByRole('button', { name: /guess: he will not court/ }).className).not.toMatch(/guessed|chosen/)
  expect(screen.getByRole('status').textContent).toMatch(/You guessed wrong/)
  cleanup()
  useApp.setState({ result: null, frame: 0, guess: 'like' })
  render(<Phone />)
  expect(screen.getByRole('button', { name: /guess: he will court/ }).className).toMatch(/guessed/)
})

test('one photo per fly; tapping it skips to the next fly; the picker jumps straight to one', () => {
  render(<Phone />)
  const img = () => screen.getByRole('img', { name: /profile photo/ }) as HTMLImageElement
  expect(img().getAttribute('src')).toBe(NAMED[0].photos[0])
  expect(document.querySelectorAll('.ph-bars span')).toHaveLength(0)
  fireEvent.click(screen.getByRole('button', { name: /skip to the next fly/ }))
  expect(img().getAttribute('src')).toBe(NAMED[1].photos[0])
  fireEvent.change(screen.getByRole('combobox', { name: /choose who he meets/ }), { target: { value: 'male' } })
  expect(screen.getByText(NAMED.find((n) => n.key === 'male')!.name, { selector: '.ph-name' })).toBeTruthy()
  expect(useApp.getState().cues).toEqual({ m_cells_fore: 81, gr32a_grn: 14.75, or67d_orn: 52.5 })
  expect(screen.getByText(/another male with male pheromones/)).toBeTruthy()   // the picker's one-line summary
})

test('a decision belongs to its fly: switching fly straightens the card', () => {
  useApp.setState({ result: result(1), frame: 99 })
  render(<Phone />)
  expect(screen.getByText('LIKE')).toBeTruthy()
  fireEvent.click(screen.getByRole('button', { name: 'next profile' }))
  expect(screen.queryByText('LIKE')).toBeNull()
  expect(document.querySelector('.ph-card.swiped-match')).toBeNull()
})
