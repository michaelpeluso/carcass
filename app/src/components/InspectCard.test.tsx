import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import InspectCard from './InspectCard'
import { useApp } from '../store'
import type { Layout, Neuron, SavedRow } from '../types'

const layout = { idx: [], xyz: [], group: [], side: [], nt: [],
  groups: { p1: [10, 11], mal: [20], vab3: [30], song_dn: [40] } } as unknown as Layout

const neuron = (over: Partial<Neuron>): Neuron => ({ idx: 0, bodyId: 12345, type: null, instance: null,
  superclass: null, somaSide: 'L', consensus_nt: 'gaba', fruDsx: null, dimorphism: null, synonyms: null,
  hemibrainType: null, statusLabel: null, ...over })

function serve(n: Neuron) {
  vi.stubGlobal('fetch', vi.fn(async () => ({ ok: true, json: async () => n, text: async () => '' })))
}

const row = (condition: string, yes: number) => ({ file: 'h2_lesions_m2_da_cva_f1', state: 'dopamine', condition,
  profile: 'virgin_female', point: 1, scene: null, n: 197, yes, ci_low: yes, ci_high: yes }) as unknown as SavedRow

beforeEach(() => useApp.setState({ cues: { f_cells_fore: 81 }, engine: 'ready',
  saved: [row('baseline', 0.442), row('lesion:p1', 0), row('lesion:mal', 0.868)] }))
afterEach(() => { cleanup(); vi.unstubAllGlobals(); useApp.getState().reset() })

test('non-study neuron gets no role sentence', async () => {
  serve(neuron({ idx: 99, type: 'Tm3', superclass: 'ol_intrinsic' }))
  render(<InspectCard idx={99} layout={layout} onClose={() => undefined} />)
  expect(await screen.findByText(/contained entirely within the optic lobe/)).toBeTruthy()
  expect(screen.getByText(/no role is claimed/)).toBeTruthy()
  expect(screen.queryByText(/Try it/)).toBeNull()
  expect(screen.getByRole('heading').textContent).toMatch(/A Tm3 neuron/)
})

test('null type → "An unnamed neuron"', async () => {
  serve(neuron({ idx: 98, type: null, superclass: 'ENS' }))
  render(<InspectCard idx={98} layout={layout} onClose={() => undefined} />)
  expect(await screen.findByText(/no role is claimed/)).toBeTruthy()
  expect(screen.getByRole('heading').textContent).toMatch(/An unnamed neuron/)
})

test('Try it only for p1 and mal', async () => {
  serve(neuron({ idx: 10, type: 'pC1_4a', superclass: 'cb_intrinsic' }))
  render(<InspectCard idx={10} layout={layout} onClose={() => undefined} />)
  expect(await screen.findByText(/one of 2 in this group/)).toBeTruthy()
  expect(screen.getByText(/Chance he courts Vera/).textContent).toMatch(/44%.*→.*0%/)
  expect(screen.getByText(/Try it/)).toBeTruthy()
  cleanup()
  serve(neuron({ idx: 30, type: 'vAB3', superclass: 'ascending_neuron' }))
  render(<InspectCard idx={30} layout={layout} onClose={() => undefined} />)
  expect(await screen.findByText(/one of 1 in this group/)).toBeTruthy()
  expect(screen.queryByText(/Try it/)).toBeNull()
  expect(screen.getByText(/No documented cut/)).toBeTruthy()
})

test('Run it live sets lesions and calls meet', async () => {
  serve(neuron({ idx: 20, type: 'mAL', superclass: 'cb_intrinsic' }))
  const meet = vi.fn(async () => undefined)
  useApp.setState({ meet })
  render(<InspectCard idx={20} layout={layout} onClose={() => undefined} />)
  fireEvent.click(await screen.findByRole('button', { name: 'Run it live' }))
  expect(useApp.getState().state.lesions).toEqual(['mal'])
  expect(meet).toHaveBeenCalledOnce()
})

test('the card has one ?', async () => {
  serve(neuron({ idx: 99 }))
  render(<InspectCard idx={99} layout={layout} onClose={() => undefined} />)
  expect(screen.getAllByRole('button', { name: /Explain/ })).toHaveLength(1)
})
