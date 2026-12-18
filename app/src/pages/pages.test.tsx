import { afterEach, expect, test, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { pageOf } from '../App'
import Home, { HOME_FIGS, PAGE_CARDS, SECTIONS, headline } from './Home'
import { findTerm } from '../glossary'
import fixture from '../components/mind/fixture.json'
import type { MindPayload } from '../types'
import { pct } from '../components/mind/figkit'
import Limits from './Limits'
import Circuit, { nodeBoxes } from './Circuit'
import { EDGES, STAGES } from '../components/FlowChart'
import { DEV_WORDING } from './devWording.testutil'
import { CLAIMS, HELP, ROLES } from '../sources'
import { THEMES, useTheme } from '../theme'

afterEach(() => { cleanup(); vi.unstubAllGlobals() })

const stub = (routes: Record<string, unknown>) => vi.stubGlobal('fetch', async (url: string) => {
  const key = url.replace('/api/', '')
  return { ok: key in routes, json: async () => routes[key], text: async () => 'n/a' }
})

test('routes: home by default, each built page by its hash', () => {
  expect(pageOf('')).toBe('home')
  expect(pageOf('#/')).toBe('home')
  for (const p of ['dashboard', 'mind', 'limits', 'circuit', 'sources'] as const) expect(pageOf(`#/${p}`)).toBe(p)
  expect(pageOf('#/sources/paper/kallman2015')).toBe('sources')
})

test('Home: every section, a card for every page, and every marked term in the glossary', () => {
  stub({})
  render(<Home />)
  expect(screen.getAllByText(/166,700/, { selector: 'p' }).length).toBeGreaterThan(0)
  const heads = [...document.querySelectorAll('section.sec .sh')].map((h) => `${h.querySelector('.n')!.textContent}${h.querySelector('h2')!.textContent}`)
  expect(heads).toEqual(SECTIONS.map(([, t], i) => `${i + 1}${t}`))
  for (const c of PAGE_CARDS) expect(screen.getAllByText(c.title).length).toBeGreaterThan(0)
  expect(document.querySelectorAll('a.home-card')).toHaveLength(PAGE_CARDS.filter((c) => c.href).length)
  const marked = [...document.querySelectorAll('[data-term]')].map((e) => e.getAttribute('data-term') ?? '')
  expect(marked.length).toBeGreaterThan(30)
  for (const id of marked) expect(findTerm(id), id).toBeTruthy()
})

test('Home: the headline numbers come from the saved results, none while the server is down', async () => {
  const d = fixture as unknown as MindPayload
  const h = headline(d)
  const cell = (state: string, profile: string) => d.h0.cells.find((c) => c.state === state && c.profile === profile && c.point === 1)!.yes
  expect(h.wiringF).toBe(cell('wiring', 'virgin_female'))
  expect(h.daM).toBe(cell('dopamine', 'male'))
  expect(h.fly).toBe(d.h4.fly.target)
  expect(h.p1F[1]).toBe(d.h2.cells.find((c) => c.file.startsWith('h2_lesions') && c.condition === 'lesion:p1' && c.profile === 'virgin_female' && c.point === 1)!.yes)
  expect(h.heldN).toBe(d.tally.h0.held_out_n)
  stub({ mind: fixture })
  render(<Home />)
  await screen.findByText(/Wiring alone/, { selector: '.fk' })
  expect(document.querySelector('.found')!.textContent).toContain(pct(h.daF!))
  const hero = document.querySelector('.hero')!.textContent ?? ''
  for (const v of [h.wiringF!, h.daF!, h.fly!]) expect(hero).toContain(pct(v))
  expect(document.querySelector('.hero img')!.getAttribute('src')).toMatch(/^\/home\/meeting-(journal|instrument)\.png$/)
  cleanup()
  stub({})
  render(<Home />)
  await screen.findByText(/Saved results are unavailable/)
  expect(document.querySelector('.hero')!.textContent).not.toMatch(/\d%/)
  expect(document.querySelector('.found')).toBeNull()
})

// The Limitations page (2026-12-05/06): reader summaries from limitations.ts in the Parameters page's style, the
// fitted values live from the ledger.
const fitRow = (name: string, extra: object = {}) => ({ name, group: name.split('.')[0], value: 1, sweep: null,
  unit: 'mV', desc: `${name} desc`, scaffold: null, source: 'shiu2024', note: 'fitted, not measured', fitted: true, ...extra })

test('Limitations: entries grouped like Parameters, fitted rows from the ledger, no development wording', async () => {
  const { useApp } = await import('../store')
  const { LIMIT_GROUPS } = await import('../limitations')
  stub({})
  useApp.setState({ ledger: [fitRow('lif.w_syn'), fitRow('new.thing', { desc: 'a new fit' }),
    fitRow('lif.tau', { fitted: false })] as never, literature: {} })
  render(<Limits hash="#/limits" />)
  const heads = [...document.querySelectorAll('main section.sec h2')].map((h) => h.textContent)
  expect(heads).toEqual([...LIMIT_GROUPS.map(([, head]) => head), 'Other fitted values'])
  expect(document.querySelector('#lg-wiring .sh .tags')!.textContent).toBe('How the wiring becomes a network')
  expect(document.getElementById('lim-lif.w_syn')?.closest('#lg-wiring')).toBeTruthy()
  expect(screen.queryByText('lif.tau')).toBeNull()
  expect(document.querySelector('#lg-other-fitted')!.textContent).toContain('A new fit')
  expect(screen.getByText('31 of 31 limitations')).toBeTruthy()
  expect(document.body.textContent).not.toMatch(DEV_WORDING)
})

test('Limitations: badges filter and search narrows; no hits empties page and rail', async () => {
  const { useApp } = await import('../store')
  stub({})
  useApp.setState({ ledger: [], literature: {} })
  render(<Limits hash="#/limits" />)
  const rowBadges = () => [...document.querySelectorAll('main table .kind')].map((b) => b.textContent)
  fireEvent.click(screen.getByRole('button', { name: 'Open problem' }))
  expect(new Set(rowBadges())).toEqual(new Set(['Open problem']))
  fireEvent.click(screen.getByRole('button', { name: 'Open problem' }))
  expect(new Set(rowBadges())).toEqual(new Set(['Assumption', 'Open problem']))
  fireEvent.change(screen.getByLabelText('search the limitations'), { target: { value: 'zzzz' } })
  expect(screen.getByText('0 of 29 limitations')).toBeTruthy()
  expect(document.querySelectorAll('main section.sec')).toHaveLength(0)
  expect(document.querySelectorAll('nav.rail a')).toHaveLength(0)
})

test('Limitations: server down shows the 29 entries and no fitted group', async () => {
  const { useApp } = await import('../store')
  stub({})
  useApp.setState({ ledger: [], literature: {} })
  render(<Limits hash="#/limits" />)
  expect(screen.getByText('29 of 29 limitations')).toBeTruthy()
  expect(document.querySelectorAll('main section.sec')).toHaveLength(7)
  expect(document.querySelector('#lg-other-fitted')).toBeNull()
})

test('Limitations: #/limits/C6 highlights the row that covers B2 and C6', async () => {
  const { useApp } = await import('../store')
  stub({})
  useApp.setState({ ledger: [], literature: {} })
  render(<Limits hash="#/limits/C6" />)
  expect(document.getElementById('lim-C6')!.closest('tr')!.className).toBe('hl')
  expect(document.getElementById('lim-B2')!.closest('tr')!.className).toBe('hl')
})

test('Limitations figure: a marker per drawn group, each scrolls to its section, theme colours only', async () => {
  const { useApp } = await import('../store')
  const { LIMIT_GROUPS } = await import('../limitations')
  stub({})
  useApp.setState({ ledger: [], literature: {} })
  const scroll = vi.fn()
  Element.prototype.scrollIntoView = scroll
  render(<Limits hash="#/limits" />)
  const markers = [...document.querySelectorAll('.limits-map [data-group]')]
  expect(markers.map((m) => m.getAttribute('data-group'))).toEqual(LIMIT_GROUPS.map(([g]) => g).filter((g) => g !== 'experiments'))
  fireEvent.click(document.querySelector('.limits-map [data-group="readout"]')!)
  expect(scroll.mock.contexts.map((c) => (c as Element).id)).toContain('lg-readout')
  const svg = document.querySelector('svg.limits-map')!
  expect(svg.outerHTML).not.toMatch(/(fill|stroke)="#/)
  expect(svg.querySelectorAll('title')).toHaveLength(0)
  delete (Element.prototype as { scrollIntoView?: unknown }).scrollIntoView
})

// Group D (2026-12-08, "just add the sentence"): §4 says how much of each animal's brain is mapped, each number
// cited where it stands.
test('Home §4 cites a source for every brain-size number', () => {
  stub({})
  render(<Home />)
  const para = [...document.querySelectorAll('#history p')].find((p) => p.textContent!.includes('166,700'))!
  const cited = (n: string, key: string) => {
    const html = para.innerHTML
    const at = html.indexOf(n)
    expect(at, n).toBeGreaterThan(-1)
    expect(html.slice(at, at + 400), `${n} cites ${key}`).toContain(`#/sources/paper/${key}`)
  }
  cited('57,000', 'shapsoncoe2024')
  cited('86 billion', 'azevedo2009')
  cited('mouse visual cortex', 'microns2025')
  cited('71 million', 'herculanohouzel2006')
  expect(para.textContent).toContain('about a third of them neurons')   // H01's 57,000 are cells, 2:1 glia
  expect(para.textContent).toContain('71 million neurons')
})

// Group D (2026-12-08): Home's figures, all in the Home style, numbered in page order and drawn for both themes.
test('Home: figures 1-6 in page order, each themed and in its section', () => {
  stub({})
  for (const id of ['journal', 'instrument'] as const) {
    useTheme.getState().setTheme(id)
    render(<Home />)
    const figs = [...document.querySelectorAll('figure')]
    expect(figs.map((f) => f.querySelector('img')!.getAttribute('src'))).toEqual(HOME_FIGS.map((f) => `/home/${f.name}-${id}.png`))
    expect(figs.map((f) => f.querySelector('figcaption b')!.textContent)).toEqual(HOME_FIGS.map((f) => `Fig. ${f.n}`))
    HOME_FIGS.slice(1).forEach((f, i) => expect(figs[i + 1].closest('section')!.id).toBe(f.section))
    for (const f of figs) expect(f.textContent).not.toMatch(DEV_WORDING)
    cleanup()
  }
  useTheme.getState().setTheme('journal')
})

test('Home figures exist for both styles, and Fig. 2 names the seed of its recorded run', async () => {
  const { existsSync, readFileSync } = await import('node:fs')
  for (const f of HOME_FIGS) for (const s of ['journal', 'instrument']) expect(existsSync(`public/home/${f.name}-${s}.png`), f.name).toBe(true)
  const seed = JSON.parse(readFileSync('../results/app/home_figures.json', 'utf-8')).encounter.seed
  stub({})
  render(<Home />)
  const enc = JSON.parse(readFileSync('../results/app/home_figures.json', 'utf-8')).encounter
  const cap = document.querySelector('#fly figcaption')!.textContent!
  expect(cap).toContain(`seed ${seed}`)
  expect(cap).toContain(`${enc.song_onset_ms} ms`)
  expect(cap).not.toMatch(/nothing fires/i)   // ambient smell cells fire throughout; only the drawn rows are silent
})

test('Fig. 4 caption: no placeholder before the ledger loads, the model values once it has', async () => {
  const { useApp } = await import('../store')
  stub({})
  useApp.setState({ ledger: [] })
  render(<Home />)
  const cap = () => [...document.querySelectorAll('figure')].find((f) => f.querySelector('img')!.getAttribute('src')!.includes('/neuron-'))!.querySelector('figcaption')!.textContent!
  expect(cap()).not.toContain('…')
  expect(cap()).toContain('Its settings are the model’s; the inputs')
  cleanup()
  const v = (name: string, value: number) => ({ name, group: 'lif', value, sweep: null, unit: null, desc: '' })
  useApp.setState({ ledger: [v('lif.v_rest', -52), v('lif.v_threshold', -45), v('lif.tau_membrane', 20)] as never })
  render(<Home />)
  expect(cap()).toContain('(rest −52 mV, threshold −45 mV, a 20 ms leak)')
  useApp.setState({ ledger: [] })
})

test('every study group has a role sentence backed by a checked claim', () => {
  for (const g of STAGES.flatMap((s) => [...s.groups])) {
    expect(ROLES[g].sentence, g).not.toBe('')
    const claim = CLAIMS.find((c) => c.id === ROLES[g].claim)
    expect(claim, g).toBeTruthy()
    expect(claim!.checked, g).toMatch(/^\d{4}-\d{2}-\d{2}$/)
  }
  expect(ROLES.m_cells_fore.sentence).toContain('wing extension')   // Kallman Fig. 1H measures wing extension, not song
})

// Group D (2026-12-07): the cell groups read as four stages in order, each group marked by its colour, with the
// stage drawn on the connectome beside it.
const rgb = (hex: string) => `rgb(${[1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)).join(', ')})`
test('Circuit: cell groups run in stage order with a colour bar per group and a stage image', () => {
  stub({})
  for (const id of ['journal', 'instrument'] as const) {
    useTheme.getState().setTheme(id)
    render(<Circuit layout={null} />)
    const sec = document.getElementById('c-groups')!
    expect([...sec.querySelectorAll('.c-stage h3')].map((h) => h.textContent)).toEqual(STAGES.map((s) => s.label))
    const groups = STAGES.flatMap((s) => [...s.groups])
    const entries = [...sec.querySelectorAll<HTMLElement>('.c-group')]
    expect(entries.map((e) => e.querySelector('b')!.textContent)).toEqual(groups.map((g) => ROLES[g].plain))
    entries.forEach((e, i) => expect(e.style.borderLeftColor).toBe(rgb(THEMES[id].groups[groups[i]])))
    expect([...sec.querySelectorAll('img.c-stage-img')].map((i) => i.getAttribute('src')))
      .toEqual([1, 2, 3, 4].map((n) => `/circuit/stage-${n}-${id}.png`))
    expect(sec.querySelector('.lim-card')).toBeNull()
    const text = sec.textContent ?? ''
    for (const f of HELP.flow.items.filter((f) => EDGES.some((e) => e.help === f.label))) {
      expect(text.split(`${f.label}.`).length - 1).toBe(1)
    }
    expect(text).not.toMatch(DEV_WORDING)
    cleanup()
  }
  useTheme.getState().setTheme('journal')
})

test('Circuit: every stage group is a node and every documented route an edge; reachability rows from the server', async () => {
  stub({ reachability: { hops: 3, n_null: 100, noise_threshold: 11, rows: [
    { edges: 'all edges', source: 'F cells', n_source: 65, target: 'P1', hop: 3, input_fraction: 0.0058, signed: -0.0039,
      null_mean: 0.0003, percentile: 100 }] } })
  render(<Circuit layout={null} />)
  for (const g of STAGES.flatMap((s) => s.groups)) expect(document.querySelector(`[data-node="${g}"]`)).toBeTruthy()
  for (const e of EDGES) expect(document.querySelector(`[data-edge="${e.from}-${e.to}"]`)).toBeTruthy()
  expect(Object.keys(nodeBoxes())).toHaveLength(STAGES.flatMap((s) => s.groups).length)
  await waitFor(() => expect(screen.getByText('0.58%')).toBeTruthy())
})

// Group C (2026-12-05): every course reading Home names is cited, and each author is introduced.
test('Home cites every course reading it names and introduces each author', () => {
  stub({})
  render(<Home />)
  for (const k of ['marr1982', 'thagard2005', 'langley2009', 'brooks1991', 'rogers2014', 'simon1996'])
    expect(document.querySelector(`a.cite[href="#/sources/paper/${k}"]`), k).toBeTruthy()
  for (const name of ['David Marr', 'Paul Thagard', 'Rodney Brooks', 'Herbert Simon', 'Timothy Rogers', 'Pat Langley'])
    expect(document.body.textContent, name).toContain(name)
})

test('every stored string names readings in their short form', async () => {
  const { HELP } = await import('../sources')
  const { TERMS } = await import('../glossary')
  const texts = [...Object.values(HELP).flatMap((h) => [h.intro, ...h.items.map((i) => i.plain)]), ...TERMS.map((t) => t.text)]
  for (const t of texts) expect(t).not.toMatch(/Rogers & McClelland|Langley, Laird & Rogers|\(\d{4}, (section|pp?\.)/)
})

// Group C items 8 and 9 (2026-12-05): Home explains neural networks and machine learning, and its text links
// every other page (not only the page cards at the end).
test('Home: §5 explains neural networks and machine learning and links every page', () => {
  stub({})
  render(<Home />)
  expect(screen.getByRole('heading', { name: 'Connectomes, neural networks and machine learning' })).toBeTruthy()
  expect(document.querySelector('#simulation a.cite[href="#/sources/paper/lecun2015"]')).toBeTruthy()
  const inText = [...document.querySelectorAll('main section.sec:not(#explore) a')].map((a) => a.getAttribute('href'))
  for (const h of ['#/dashboard', '#/findings', '#/circuit', '#/limitations', '#/parameters', '#/references'])
    expect(inText, h).toContain(h)
})

// Group C item 7 (2026-12-05): no development history and no mention of authorship, in first or
// third person.

test('pages show no development history', async () => {
  const { useApp } = await import('../store')
  const { default: Ledger } = await import('./Ledger')
  const { default: Sources } = await import('./Sources')
  const { HELP } = await import('../sources')
  const { TERMS } = await import('../glossary')
  stub({})
  useApp.setState({ ledger: [{ name: 'lif.w_syn', group: 'lif', value: 1, sweep: null, unit: null, desc: 'weight',
    scaffold: 'B2', source: 'shiu2024', note: null, fitted: true }] as never })
  for (const page of [<Home key="h" />, <Circuit key="c" layout={null} />, <Ledger key="l" hash="#/parameters" />,
    <Sources key="s" hash="#/sources" />, <Limits key="lim" hash="#/limits" />]) {
    render(page)
    expect(document.body.textContent).not.toMatch(DEV_WORDING)
    cleanup()
  }
  for (const h of Object.values(HELP)) for (const t of [h.intro, ...h.items.map((i) => i.plain)]) expect(t).not.toMatch(DEV_WORDING)
  for (const t of TERMS) expect(t.text).not.toMatch(DEV_WORDING)
})

// 2026-12-04: the scientific name is the heading and the plain line sits beside it as its tag.
test('Ledger: groups headed by their scientific name with the plain line as tag, kinds from the payload, #/ledger/<key> highlights its row', async () => {
  const { useApp } = await import('../store')
  const { default: Ledger, kindOf } = await import('./Ledger')
  const row = (name: string, extra: object) => ({ name, group: name.split('.')[0], value: 1, sweep: null, unit: null,
    desc: name, scaffold: null, source: 'shiu2024', note: null, fitted: false, ...extra })
  useApp.setState({ ledger: [row('lif.v_rest', {}), row('lif.w_syn', { fitted: true }), row('vision.gain_hz', { sweep: [1, 2] }),
    row('app.frame_ms', {})] as never, literature: {} })
  render(<Ledger hash="#/ledger/lif.w_syn" />)
  expect(screen.getByRole('heading', { name: 'Leaky integrate-and-fire constants' })).toBeTruthy()
  expect(screen.queryByRole('heading', { name: /How each neuron fires/ })).toBeNull()
  expect(document.querySelector('#lg-lif .sh .tags')!.textContent).toBe('How each neuron fires')
  expect(screen.getByRole('heading', { name: 'Visual input (flyvis eye model)' })).toBeTruthy()
  expect(document.querySelector('#lg-vision .sh .tags')!.textContent).toBe('From the eyes to the brain')
  expect(document.getElementById('ledger-lif.w_syn')!.className).toBe('hl')
  expect(kindOf(row('lif.w_syn', { fitted: true }) as never)).toBe('fitted')
  expect(kindOf(row('vision.gain_hz', { sweep: [1, 2] }) as never)).toBe('sweep')
  expect(kindOf(row('app.frame_ms', {}) as never)).toBe('app')
  expect(kindOf(row('lif.v_rest', {}) as never)).toBe('paper')
  const { sentence } = await import('./Ledger')
  expect([sentence('resting potential'), sentence('mAL gain'), sentence('eLN set'), sentence('flyvis patch centre')])
    .toEqual(['Resting potential', 'mAL gain', 'eLN set', 'flyvis patch centre'])
  expect(pageOf('#/ledger/lif.w_syn')).toBe('ledger')
  expect(screen.getAllByRole('columnheader', { name: 'Type' }).length).toBeGreaterThan(0)
  expect(screen.queryByText(/project rule/)).toBeNull()
})

// 2026-12-04: the type badges above the table filter it (click one or more; click again to clear), and hovering
// one shows its glossary definition.
test('Ledger: type badges filter the table and show their glossary definition on hover', async () => {
  const { useApp } = await import('../store')
  const { default: Ledger, KIND_LABEL, KIND_TERM } = await import('./Ledger')
  const row = (name: string, extra: object) => ({ name, group: name.split('.')[0], value: 1, sweep: null, unit: null,
    desc: name, scaffold: null, source: 'shiu2024', note: null, fitted: false, ...extra })
  useApp.setState({ ledger: [row('lif.v_rest', {}), row('lif.w_syn', { fitted: true }), row('vision.gain_hz', { sweep: [1, 2] }),
    row('app.frame_ms', {})] as never, literature: {} })
  render(<Ledger hash="#/parameters" />)
  for (const k of Object.keys(KIND_LABEL) as (keyof typeof KIND_LABEL)[]) expect(findTerm(KIND_TERM[k]), k).toBeTruthy()
  const chip = (label: string) => screen.getByRole('button', { name: label })
  fireEvent.click(chip('Fitted'))
  expect(chip('Fitted').getAttribute('aria-pressed')).toBe('true')
  expect(document.getElementById('ledger-lif.w_syn')).toBeTruthy()
  expect(document.getElementById('ledger-lif.v_rest')).toBeNull()
  expect(screen.getByText('1 of 4 parameters')).toBeTruthy()
  fireEvent.click(chip('Swept'))
  expect(screen.getByText('2 of 4 parameters')).toBeTruthy()
  expect(document.getElementById('ledger-vision.gain_hz')).toBeTruthy()
  fireEvent.click(chip('Fitted')); fireEvent.click(chip('Swept'))
  expect(screen.getByText('4 of 4 parameters')).toBeTruthy()
  fireEvent.mouseMove(chip('Published'), { clientX: 20, clientY: 20 })
  expect(screen.getByRole('tooltip').textContent).toContain(findTerm(KIND_TERM.paper)!.text)
})

// Shared look (DEC-054): every long page has the rail, the page title and numbered sections.
const shell = (title: string, n: number) => {
  expect(document.querySelector('.page')).toBeTruthy()
  expect(screen.getByRole('heading', { level: 1, name: title })).toBeTruthy()
  expect(document.querySelectorAll('nav.rail a')).toHaveLength(n)
  expect(document.querySelectorAll('section.sec')).toHaveLength(n)
}

test('Circuit, Limitations and References use the shared page layout', async () => {
  stub({})
  render(<Circuit layout={null} />)
  shell('The courtship circuit from sense to song', 4)
  cleanup()
  render(<Limits hash="#/limits" />)
  shell('Assumptions, known problems and fitted values', 7)
  cleanup()
  const { default: Sources } = await import('./Sources')
  render(<Sources hash="#/sources" />)
  shell('Sources and references', 5)
})

test('Parameters: one rail entry per group shown, and no jump links under the search', async () => {
  const { useApp } = await import('../store')
  const { default: Ledger } = await import('./Ledger')
  const row = (name: string) => ({ name, group: name.split('.')[0], value: 1, sweep: null, unit: null, desc: name,
    scaffold: null, source: null, note: null, fitted: false })
  useApp.setState({ ledger: [row('lif.v_rest'), row('vision.gain_hz'), row('app.frame_ms')] as never, literature: {} })
  render(<Ledger hash="#/ledger" />)
  shell('Model parameters and their sources', 3)
  expect(document.querySelector('.ledger-jump')).toBeNull()
})

test('routes: the new page names and every old link open the same pages', () => {
  const map: [string, string][] = [['#/overview', 'home'], ['#/findings', 'mind'], ['#/limitations', 'limits'],
    ['#/parameters', 'ledger'], ['#/references', 'sources'], ['#/circuit', 'circuit'], ['#/dashboard', 'dashboard'],
    ['#/mind', 'mind'], ['#/ledger/lif.w_syn', 'ledger'], ['#/sources/paper/kallman2015', 'sources'], ['#/limits', 'limits'],
    ['#/', 'home']]
  for (const [h, p] of map) expect(pageOf(h), h).toBe(p)
})

test('the top bar names the pages plainly and stays above the page but below the glossary and tips', async () => {
  stub({})
  const { default: App } = await import('../App')
  render(<App />)
  const names = [...document.querySelectorAll('.nav a')].map((a) => a.textContent)
  expect(names.slice(0, 7)).toEqual(['Overview', 'Dashboard', 'Findings', 'Circuit', 'Limitations', 'Parameters', 'References'])
  const { readFileSync } = await import('node:fs')
  const { resolve } = await import('node:path')
  const css = readFileSync(resolve(__dirname, '../theme.css'), 'utf8')
  const z = (sel: string) => Number(css.split('}').filter((r: string) => r.split('{')[0].trim().split(/,\s*/).includes(sel))
    .map((r: string) => r.match(/z-index:\s*(\d+)/)?.[1]).filter(Boolean).pop())
  expect(css).toMatch(/\.nav \{[^}]*position: sticky; top: 0;/)
  expect(z('.nav')).toBeGreaterThan(0)
  expect(z('.nav')).toBeLessThan(z('.glossary'))
  expect(z('.nav')).toBeLessThan(z('.flow-tip'))
})

// Glossary marks (DEC-055): each glossary word once per page, never inside a heading, link, button or reference entry.
const checkMarks = (min: number, page: string) => {
  const marks = [...document.querySelectorAll('main [data-term]')]
  const ids = marks.map((m) => m.getAttribute('data-term'))
  expect(marks.length, page).toBeGreaterThanOrEqual(min)
  expect(new Set(ids).size, `repeated: ${ids.filter((x, i) => ids.indexOf(x) !== i)}`).toBe(ids.length)
  for (const m of marks) expect(m.closest('h1, h2, h3, h4, h5, h6, a, button, .ieee-list'), m.textContent ?? '').toBeNull()
  return new Set(ids)
}

test('glossary marks on Overview, Circuit, Limitations, Parameters and References', async () => {
  stub({})
  render(<Home />)
  const home = checkMarks(20, 'Overview')
  for (const id of ['em', 'poisson', 'hypothesis', 'malecns']) expect(home.has(id), id).toBe(true)
  cleanup()
  render(<Circuit layout={null} />)
  checkMarks(10, 'Circuit')
  cleanup()
  render(<Limits />)
  checkMarks(5, 'Limitations')   // server data off: its static prose only (62 marks live, 12-02)
  cleanup()
  const { default: Ledger } = await import('./Ledger')
  render(<Ledger hash="#/ledger" />)
  checkMarks(3, 'Parameters')   // no ledger rows without the server (38 marks live, 12-02)
  cleanup()
  const { default: Sources } = await import('./Sources')
  render(<Sources hash="#/sources" />)
  checkMarks(2, 'References')   // prose only; the reference list is never marked
})

test('glossary marks on Findings, criterion and sensitivity among them', async () => {
  vi.stubGlobal('fetch', async (url: string) => ({ ok: url === '/api/mind', json: async () => (url === '/api/mind' ? fixture : null),
    text: async () => 'n/a' }))
  const { default: Mind } = await import('./Mind')
  render(<Mind />)
  await waitFor(() => expect(document.querySelectorAll('main [data-term]').length).toBeGreaterThanOrEqual(15))
  const ids = checkMarks(15, 'Findings')
  expect(ids.has('criterion')).toBe(true)
  expect(ids.has('dprime')).toBe(true)
})

test('no browser tooltips on the text pages or the top bar (DEC-055)', async () => {
  const none = () => {
    expect([...document.querySelectorAll('[title]')].map((e) => e.outerHTML.slice(0, 80))).toEqual([])
    expect(document.querySelectorAll('svg title')).toHaveLength(0)
  }
  vi.stubGlobal('fetch', async (url: string) => ({ ok: url === '/api/mind', json: async () => (url === '/api/mind' ? fixture : null),
    text: async () => 'n/a' }))
  const { default: Mind } = await import('./Mind')
  render(<Mind />)
  await waitFor(() => expect(document.querySelectorAll('main svg').length).toBeGreaterThan(3))
  none()
  cleanup()
  const { default: App } = await import('../App')
  render(<App />)
  none()
  cleanup()
  for (const el of [<Home key="h" />, <Circuit key="c" layout={null} />, <Limits key="l" />]) { render(el); none(); cleanup() }
})

test('the top bar has no hover boxes (2026-12-02)', async () => {
  const { default: App } = await import('../App')
  render(<App />)
  const bar = [...document.querySelectorAll('.nav, .nav *')]
  expect(bar.length).toBeGreaterThan(8)
  for (const e of bar) { fireEvent.mouseMove(e, { clientX: 10, clientY: 10 }); fireEvent.focus(e) }
  expect(document.querySelectorAll('[role=tooltip]')).toHaveLength(0)
})
