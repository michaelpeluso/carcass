import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import Dashboard from './Dashboard'
import { parseSourcesHash } from './Sources'
import { HELP, MIND_PANELS, sourceHref, type PanelId } from '../sources'
import { useApp } from '../store'
import type { Layout } from '../types'

const layout = { idx: [1, 2], xyz: [0, 0, 0, 0.1, 0.1, 0.1], group: ['p1', ''], side: ['L', 'R'], nt: ['', ''],
  groups: { p1: [1], song_dn: [], mal: [], vab3: [] } } as unknown as Layout

let WIDTH = 1300
class FakeResizeObserver {
  cb: (e: { contentRect: { width: number; height: number } }[]) => void
  constructor(cb: (e: { contentRect: { width: number; height: number } }[]) => void) { this.cb = cb }
  observe() { this.cb([{ contentRect: { width: WIDTH, height: 900 } }]) }
  disconnect() {}
}

beforeEach(() => {
  vi.stubGlobal('ResizeObserver', FakeResizeObserver)
  vi.stubGlobal('fetch', vi.fn(async () => ({ ok: false, json: async () => null, text: async () => 'offline' })))
  localStorage.clear()
  useApp.setState({ engine: 'offline' })
})
afterEach(() => { WIDTH = 1300; cleanup(); vi.unstubAllGlobals(); useApp.getState().reset() })

test('every panel has exactly one ? and no panel has two', () => {
  render(<Dashboard layout={layout} />)
  const titles = screen.getAllByRole('button', { name: /^Explain: / }).map((b) => b.getAttribute('aria-label'))
  // inspect opens on click; dotError shows only with a moving-target scene; MIND_PANELS are the Mind page's
  const notHere = new Set<string>(['inspect', 'dotError', ...MIND_PANELS])
  const expected = (Object.entries(HELP) as [PanelId, { title: string }][]).filter(([id]) => !notHere.has(id))
    .map(([, h]) => `Explain: ${h.title}`)
  expect([...titles].sort()).toEqual([...expected].sort())   // each panel once, none twice, none missing
})

test('every .panel holds at most one ?', () => {
  const { container } = render(<Dashboard layout={layout} />)
  for (const panel of container.querySelectorAll('.panel')) {
    const own = [...panel.querySelectorAll('.q')].filter((q) => q.closest('.panel') === panel)
    expect(own.length).toBeLessThanOrEqual(1)
  }
})

test('every HELP ref resolves to a Sources entry', () => {
  for (const help of Object.values(HELP)) {
    for (const it of help.items) {
      for (const ref of it.refs) {
        const href = sourceHref(ref, 'runs/app/20261127-x-encounter.json')
        const kind = href.startsWith('#/ledger/') ? 'ledger' : parseSourcesHash(href)?.kind   // the Ledger page (round 11)
        expect(['paper', 'ledger', 'result', 'run', 'fiction']).toContain(kind)
      }
    }
  }
})

test('the header asks the question and shows the live state (it replaces the round-9 intro strip)', () => {
  render(<Dashboard layout={layout} />)
  expect(screen.getByText('Can a wiring diagram decide?')).toBeTruthy()
  expect(screen.queryByRole('note')).toBeNull()
  const state = document.querySelector('.head .state')!
  expect(state.textContent).toMatch(/meeting .*seed 0/)
})

test('a desk-width dashboard puts the inputs in the left rail and the outputs in the right', () => {
  const { container } = render(<Dashboard layout={layout} />)
  expect(container.querySelector('.r10')!.getAttribute('data-mode')).toBe('desk')
  expect([...container.querySelectorAll('.rail.left .mod .code')].map((e) => e.textContent)).toEqual(['IN·1', 'IN·2', 'IN·3'])
  expect([...container.querySelectorAll('.rail.right .mod .code')].map((e) => e.textContent))
    .toEqual(['OUT·1', 'OUT·2', 'OUT·3', 'OUT·4'])
})

test('renders with the engine offline: Meet is disabled and nothing throws', () => {
  render(<Dashboard layout={null} />)
  expect((screen.getByRole('button', { name: /^Meet: run/ }) as HTMLButtonElement).disabled).toBe(true)
  expect(screen.getByText(/Guess with/)).toBeTruthy()
})

test('under 1100 px the rails fold into a dock: tabs for every module, one input and one output plate', () => {
  WIDTH = 900
  const { container } = render(<Dashboard layout={layout} />)
  expect(container.querySelector('.r10')!.getAttribute('data-mode')).toBe('dock')
  expect(container.querySelector('.rail')).toBeNull()
  expect(screen.getAllByRole('tab')).toHaveLength(7)
  expect([...container.querySelectorAll('.dock .mod .code')].map((e) => e.textContent)).toEqual(['IN·1', 'OUT·1'])
  fireEvent.click(screen.getByRole('tab', { name: 'Decision cells' }))
  expect([...container.querySelectorAll('.dock .mod .code')].map((e) => e.textContent)).toEqual(['IN·1', 'OUT·3'])
})

test('under 760 px the page is three phone screens: Meet, His brain, Details', () => {
  WIDTH = 390
  const { container } = render(<Dashboard layout={layout} />)
  expect(container.querySelector('.r10')!.getAttribute('data-mode')).toBe('phone')
  expect(screen.getByRole('button', { name: /^Meet: run/ })).toBeTruthy()            // Meet first
  fireEvent.click(screen.getByRole('tab', { name: /Details/ }))
  expect(screen.queryByRole('button', { name: /^Meet: run/ })).toBeNull()
  expect(container.querySelectorAll('.details .mod')).toHaveLength(1)
  fireEvent.click(screen.getByRole('button', { name: 'Go vs brake' }))
  expect(container.querySelector('.details .mod .code')!.textContent).toBe('OUT·2')
})

test('no browser tooltips on the Dashboard: every hover box is the app\'s own (DEC-055)', () => {
  const { container } = render(<Dashboard layout={layout} />)
  expect([...container.querySelectorAll('[title]')].map((e) => e.outerHTML.slice(0, 80))).toEqual([])
  expect(container.querySelectorAll('svg title')).toHaveLength(0)
})

test('the Dashboard shows hover boxes only on the neuron flow (2026-12-02)', () => {
  const { container } = render(<Dashboard layout={layout} />)
  const outside = [...container.querySelectorAll('*')].filter((e) => !e.closest('.flow-layer'))
  expect(outside.length).toBeGreaterThan(50)
  for (const e of outside) {
    fireEvent.mouseMove(e, { clientX: 10, clientY: 10 })
    fireEvent.focus(e)
  }
  expect(document.querySelectorAll('[role=tooltip]')).toHaveLength(0)
})
