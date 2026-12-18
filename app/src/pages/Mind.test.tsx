import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import Mind, { RETRY_MS, withoutDevRefs } from './Mind'
import { pageOf } from '../App'
import { HELP, MIND_PANELS } from '../sources'
import fixture from '../components/mind/fixture.json'
import { pct } from '../components/mind/figkit'
import type { MindPayload } from '../types'
import { DEV_WORDING } from './devWording.testutil'

const d = fixture as unknown as MindPayload
const ready = () => screen.findByText(/held-out tests pass/)

beforeEach(() => {
  vi.stubGlobal('fetch', vi.fn(async (url: string) => ({
    ok: url === '/api/mind', json: async () => (url === '/api/mind' ? fixture : null), text: async () => 'n/a',
  })))
})
afterEach(() => { cleanup(); vi.unstubAllGlobals() })

test('the five questions run in the order of the argument, each with exactly one ?', async () => {
  const { container } = render(<Mind />)
  await ready()
  const sections = [...container.querySelectorAll('section[data-panel]')]
  expect(sections.map((s) => s.getAttribute('data-panel'))).toEqual(MIND_PANELS)
  expect(sections.map((s) => s.id)).toEqual(['s1', 's2', 's3', 's4', 's5'])
  for (const s of sections) {
    const qs = s.querySelectorAll('.q')
    expect(qs).toHaveLength(1)
    expect(qs[0].getAttribute('aria-label')).toBe(`Explain: ${HELP[s.getAttribute('data-panel') as keyof typeof HELP].title}`)
  }
})

test('the page opens with its main finding and a summary module per question', async () => {
  const { container } = render(<Mind />)
  await ready()
  expect(container.querySelector('.thesis')!.textContent).toMatch(/not a reflex/)
  expect(container.querySelectorAll('.score a')).toHaveLength(5)
})

test('the held-out count comes from the payload', async () => {
  render(<Mind />)
  const passed = d.h0.held_out.filter((i) => i.passes === true).length
  expect(await screen.findByText(`${passed} of ${d.h0.held_out.length}`)).toBeTruthy()
})

test('the ladder steps from the bare wiring to the dopamine state with saved rates', async () => {
  const { container } = render(<Mind />)
  await ready()
  const fig = container.querySelector('#s1 .fig')!
  const dopamine = d.ladder.find((r) => r.rung === 'dopamine')!.cells.find((c) => c.profile === 'virgin_female')!.yes!
  expect(fig.textContent).toContain(pct(dopamine))
  fireEvent.click(screen.getByRole('button', { name: 'Wiring alone' }))
  expect(fig.textContent).toMatch(/never to a virgin/)
  fireEvent.click(screen.getByRole('button', { name: '+ resting activity' }))
  expect(fig.textContent).toMatch(/already singing/)
})

test('the lesion picker shows the Or67d result against the fly', async () => {
  const { container } = render(<Mind />)
  await ready()
  fireEvent.click(screen.getByRole('button', { name: 'Or67d silenced' }))
  const fig = container.querySelector('#s3 .fig')!
  expect(fig.textContent).toMatch(/✗ fly ↑/)
  expect(fig.textContent).toMatch(/depends on the cVA smell/)
})

test('every cue mixture is listed by name with its saved rate, and the held-out ones are marked', async () => {
  const { container } = render(<Mind />)
  await ready()
  const fig = container.querySelector('#s4 .fig')!
  const f = d.h1.cells.find((c) => c.profile === 'combo:f_cells_fore' && c.point === 1)!.yes!
  expect(fig.textContent).toContain(pct(f))
  const titles = [...fig.querySelectorAll('svg g')].map((g) => {   // each row's hover box (DEC-055)
    fireEvent.mouseMove(g, { clientX: 10, clientY: 10 })
    const tip = document.querySelector('[role=tooltip]')?.textContent
    fireEvent.mouseLeave(g)
    return tip
  })
  expect(titles).toContain('female taste + male taste + Gr32a taste + cVA smell')   // each row names its mixture on hover
  expect(titles).toContain('no partner')
  expect(fig.textContent!.match(/held out/g)!.length).toBe(d.h1.test.length)
})

test('the signal-detection points are lettered and all listed', async () => {
  const { container } = render(<Mind />)
  await ready()
  const items = [...container.querySelectorAll('#s2 .ptlist li')]
  expect(items.length).toBe(4)
  expect(items.map((li) => li.querySelector('.pl')!.textContent)).toEqual(['A', 'B', 'C', 'D'])
})

test('with the server down every question says saved results are unavailable, and nothing throws', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => { throw new Error('offline') }))
  render(<Mind />)
  const notes = await screen.findAllByText(/Saved results are unavailable/)
  expect(notes.length).toBe(5)
})

test('#/mind routes to the page', () => {
  expect(pageOf('#/mind')).toBe('mind')
})

test('loads once the server comes up after the page opened', async () => {
  vi.useFakeTimers({ shouldAdvanceTime: true })
  let calls = 0
  vi.stubGlobal('fetch', vi.fn(async () => {
    calls += 1
    if (calls === 1) throw new Error('offline')
    return { ok: true, json: async () => fixture, text: async () => '' }
  }))
  try {
    render(<Mind />)
    await screen.findAllByText(/Saved results are unavailable/)
    await vi.advanceTimersByTimeAsync(RETRY_MS)
    expect(await ready()).toBeTruthy()
  } finally { vi.useRealTimers() }
})

test('final review: the page says no more than the scored items', async () => {
  const { container } = render(<Mind />)
  await ready()
  const text = container.textContent ?? ''
  expect(container.querySelector('#s5')!.textContent).toMatch(/post hoc/)      // partners scored after the rebuild
  expect(container.querySelector('#s5')!.textContent).toMatch(/fitted on/)     // the cVA gain's fit item is named
  expect(container.querySelector('#s2')!.textContent).toMatch(/fitted, not measured/)
  expect(container.querySelector('#s2')!.textContent).toMatch(/descriptive/)
  expect(container.querySelector('#s3')!.textContent).toMatch(/never silenced\s+together/)
  expect(container.querySelector('#s4')!.textContent).toMatch(/post hoc/)
  expect(text).not.toMatch(/mAL knocked down/)
  expect(text).toMatch(/H3\) was not tested/)
  expect(container.querySelectorAll('#s2 .rv.win')).toHaveLength(1)
  expect(container.querySelector('#s2 .rv.win .badge')!.textContent).toBe('descriptive')
})

// Group C (2026-12-05): the readings the page argues from are cited, and each author is introduced.
test('the page cites its course readings and introduces each author', async () => {
  render(<Mind />)
  await ready()
  for (const k of ['thagard2005', 'marr1982', 'rogers2014', 'brooks1991', 'langley2009', 'simon1996', 'markman1999', 'bechtel1998'])
    expect(document.querySelector(`a.cite[href="#/sources/paper/${k}"]`), k).toBeTruthy()
  for (const name of ['Paul Thagard', 'David Marr', 'Timothy Rogers', 'Rodney Brooks', 'Pat Langley', 'Herbert Simon', 'Arthur Markman'])
    expect(document.body.textContent, name).toContain(name)
})

// Group C item 7 (2026-12-05): the page shows no development history.
test('the page shows no development history', async () => {
  render(<Mind />)
  await ready()
  expect(document.body.textContent).not.toMatch(DEV_WORDING)
})

// The scored items' sources come from the saved results, which name decision records; the table shows them without.
test('scored-item sources lose their decision-record references', () => {
  expect(withoutDevRefs('kurtovic2007 Fig. 4c (DEC-022)')).toBe('kurtovic2007 Fig. 4c')
  expect(withoutDevRefs('rows 38, 36 (mutants 4.4%; DEC-028); row 31 (88.5%) is context only'))
    .toBe('rows 38, 36 (mutants 4.4%); row 31 (88.5%) is context only')
  expect(withoutDevRefs('expected to fail on the wiring (C12b, DEC-028)')).toBe('expected to fail on the wiring (C12b)')
  expect(withoutDevRefs('a route (ISS-011, DEC-032)')).toBe('a route')
  expect(withoutDevRefs('no references here')).toBe('no references here')
})
