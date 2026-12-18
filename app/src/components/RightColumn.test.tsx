import { afterEach, expect, test } from 'vitest'
import { cleanup, render, screen } from '@testing-library/react'
import RightColumn, { GoBrake, sinceTouch } from './RightColumn'
import { useApp } from '../store'
import type { EncounterResult, Layout } from '../types'

afterEach(() => { cleanup(); useApp.getState().reset() })

const layout = { idx: [], xyz: [], group: [], side: [], nt: [],
  groups: { p1: [10, 11, 12], song_dn: [20, 21], mal: [30], vab3: [40] } } as unknown as Layout

const result = (vab3: number[], mal: number[]): EncounterResult => ({
  // frame 3: P1 cell 11 and song cell 21 fire; frame 1 (before touch): P1 cell 10
  frames: { frame: [1, 3, 3], neuron: [10, 11, 21], count: [1, 1, 1] }, frame_ms: 10, pre_frames: 2, n_frames: 5,
  groups: { vab3, mal, p1: [0, 1, 0, 1, 0], song_dn: [0, 0, 0, 1, 0], f_cells_fore: [0, 0, 4, 4, 0], m_cells_fore: [0, 0, 0, 0, 0] },
  transmitters: { acetylcholine: [1, 2, 3, 4, 5] }, yes: 1, already_singing: false, song_onset_ms: 10, p1_spikes: 1,
  song_spikes: 1, window_spikes: 9, seed: 0, manifest: 'x.json' })

test('go vs brake shows both counts with no winner label', () => {
  render(<GoBrake result={result([0, 9, 2, 3, 0], [0, 0, 1, 1, 7])} frame={4} />)
  expect(screen.getByTestId('go-count').textContent).toBe('5')     // frames 2..4 only
  expect(screen.getByTestId('brake-count').textContent).toBe('9')
  expect(document.body.textContent).not.toMatch(/wins|ahead|winner|beats/i)
})

test('go vs brake with no spikes shows 0 vs 0', () => {
  render(<GoBrake result={result([0, 0, 0, 0, 0], [0, 0, 0, 0, 0])} frame={4} />)
  expect(screen.getByTestId('go-count').textContent).toBe('0')
  expect(screen.getByTestId('brake-count').textContent).toBe('0')
  expect(screen.getByText('0 go and 0 brake spikes since touch.')).toBeTruthy()
})

test('raster rows = p1 + song_dn member counts', () => {
  const { container } = render(<RightColumn result={result([0, 0, 0, 0, 0], [0, 0, 0, 0, 0])} frame={4} layout={layout} />)
  const svg = container.querySelector('svg.raster')!
  expect(svg.getAttribute('data-rows')).toBe('5')
  const caption = svg.nextElementSibling!.textContent ?? ''
  expect(caption).toMatch(/3 P1 \(decision\) \+ 2 song command cells · 3 spikes so far/)
  expect(svg.nextElementSibling!.querySelectorAll('i.key')).toHaveLength(2)   // colour key (round 13)
})

test('each right-column panel has one ?', () => {
  render(<RightColumn result={null} frame={0} layout={layout} />)
  expect(screen.getAllByRole('button', { name: /Explain/ })).toHaveLength(4)
})

test('sinceTouch ignores frames before touch', () => {
  expect(sinceTouch(result([5, 5, 1, 0, 0], [0, 0, 0, 0, 0]), 'vab3', 4)).toBe(1)
})
