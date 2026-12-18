import { afterEach, expect, test } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import FlowChart, { EDGES, firedSinceTouch } from './FlowChart'
import { HELP } from '../sources'
import { useApp } from '../store'
import type { EncounterResult } from '../types'

afterEach(() => { cleanup(); useApp.getState().reset() })

const run = (groups: Record<string, number[]>): EncounterResult => ({
  frames: { frame: [], neuron: [], count: [] }, frame_ms: 10, pre_frames: 2, n_frames: 6, groups, transmitters: {},
  yes: 0, already_singing: false, song_onset_ms: null, p1_spikes: 0, song_spikes: 0, window_spikes: 0, seed: 0,
  manifest: 'runs/app/x.json' })

const draw = (result: EncounterResult | null, frame = 5) => render(
  <FlowChart result={result} frame={frame} width={800} height={500} chartX={550} sensesAnchor={[100, 80]}
    projected={{ vab3: { L: [200, 200], R: null }, mal: { L: [210, 220], R: [300, 220] }, p1: { L: [220, 150], R: [320, 150] },
      song_dn: { L: [230, 120], R: [330, 120] } }} />)

test('renders all 8 edges with a T-bar only on mal→p1', () => {
  const { container } = draw(null)
  const edges = container.querySelectorAll('g.edge')
  expect(edges).toHaveLength(8)
  const tbar = [...edges].filter((e) => e.querySelector('path')!.getAttribute('marker-end') === 'url(#fc-tbar)')
  expect(tbar.map((e) => e.getAttribute('data-edge'))).toEqual(['mal-p1'])
})

test('or67d edge is dashed', () => {
  const { container } = draw(null)
  const e = container.querySelector('g.edge[data-edge="or67d_orn-p1"] path')!
  expect(e.getAttribute('stroke-dasharray')).toBe('1 4')
  expect(container.querySelector('g.edge[data-edge="or67d_orn-p1"]')!.getAttribute('data-kind')).toBe('indirect')
})

test('edges are faded when the run has no spikes', () => {
  const zeros = Object.fromEntries(['f_cells_fore', 'm_cells_fore', 'gr32a_grn', 'or67d_orn', 'vab3', 'mal', 'p1',
    'song_dn'].map((g) => [g, [0, 0, 0, 0, 0, 0]]))
  const { container } = draw(run(zeros))
  for (const e of container.querySelectorAll('g.edge')) expect(e.getAttribute('data-active')).toBe('no')
})

test('an edge lights only after its source fires after touch', () => {
  const r = run({ f_cells_fore: [3, 0, 0, 1, 0, 0], vab3: [0, 0, 0, 0, 0, 0] })
  expect(firedSinceTouch(r, 'f_cells_fore', 1)).toBe(false)   // before touch (pre_frames = 2)
  expect(firedSinceTouch(r, 'f_cells_fore', 3)).toBe(true)
  expect(firedSinceTouch(r, 'vab3', 5)).toBe(false)
  const { container } = draw(r, 4)
  expect(container.querySelector('g.edge[data-edge="f_cells_fore-vab3"]')!.getAttribute('data-active')).toBe('yes')
  expect(container.querySelector('g.edge[data-edge="vab3-p1"]')!.getAttribute('data-active')).toBe('no')
})

test('hovering an edge shows its source name', () => {
  useApp.setState({ literature: { koganezawa2010: { short: 'Koganezawa et al. 2010', citation: '', doi: 'x', url: 'y',
    used_for: null } } })
  const { container } = draw(null)
  fireEvent.mouseMove(container.querySelector('g.edge[data-edge="gr32a_grn-mal"] .edge-hit')!)
  expect(screen.getByRole('tooltip').textContent).toMatch(/Koganezawa et al\. 2010/)
})

test('the chart renders exactly one ? button', () => {
  draw(null)
  expect(screen.getAllByRole('button', { name: /Explain/ })).toHaveLength(1)
})

test('a side with no centroid draws no leader; sensory nodes lead to the senses card', () => {
  const { container } = draw(null)
  expect(container.querySelectorAll('g.leader[data-group="vab3"]')).toHaveLength(1)
  expect(container.querySelectorAll('g.leader[data-group="p1"]')).toHaveLength(2)
  expect(container.querySelectorAll('path.leader[data-group="f_cells_fore"]')).toHaveLength(1)
})

test('every edge has its HELP.flow item', () => {
  for (const e of EDGES) expect(HELP.flow.items.some((it) => it.label === e.help), e.help).toBe(true)
})
