import { afterEach, expect, test } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import PanelHelp from './PanelHelp'
import { HELP, type PanelId } from '../sources'
import { useApp } from '../store'

afterEach(() => { cleanup(); useApp.getState().reset() })

test('one ? button per PanelHelp', () => {
  render(<div><PanelHelp panel="flow" /><PanelHelp panel="verdict" /></div>)
  expect(screen.getAllByRole('button', { name: /Explain/ })).toHaveLength(2)
})

test('every HELP item has at least one ref', () => {
  for (const [panel, help] of Object.entries(HELP)) {
    for (const it of help.items) expect(it.refs.length, `${panel}: ${it.label}`).toBeGreaterThan(0)
  }
})

test('links point into the Sources page, not straight to a DOI', () => {
  useApp.setState({ literature: { kallman2015: { short: 'Kallman et al. 2015', citation: '', doi: '10.7554/eLife.11188',
    url: 'https://doi.org/10.7554/eLife.11188', used_for: null } } })
  for (const panel of Object.keys(HELP) as PanelId[]) {
    cleanup()
    render(<PanelHelp panel={panel} />)
    fireEvent.click(screen.getByRole('button', { name: /Explain/ }))
    const links = screen.getByRole('dialog').querySelectorAll('a')
    expect(links.length).toBeGreaterThan(0)
    for (const a of links) expect(a.getAttribute('href')).toMatch(/^#\/(sources|ledger|references)/)
  }
  cleanup()
  render(<PanelHelp panel="flow" />)
  fireEvent.click(screen.getByRole('button', { name: /Explain/ }))
  const cites = [...document.querySelectorAll('a.cite')]   // IEEE numbers (2026-11-30), linking their Sources entry
  expect(cites.some((a) => a.textContent === '[1]' && a.getAttribute('href') === '#/sources/paper/kallman2015')).toBe(true)
})

test('extra refs are added to an item by label', () => {
  render(<PanelHelp panel="verdict" extra={{ 'Saved rate': [{ result: 'h1_combos_m2_cva_da_fa' }] }} />)
  fireEvent.click(screen.getByRole('button', { name: /Explain/ }))
  expect(screen.getByText('results: h1_combos_m2_cva_da_fa').getAttribute('href'))
    .toBe('#/sources/result/h1_combos_m2_cva_da_fa')
})

test('the popover renders into the page body, fixed to the viewport, so no plate can clip it (round 10)', () => {
  const { container } = render(<div style={{ overflow: 'hidden' }}><PanelHelp panel="goBrake" /></div>)
  fireEvent.click(screen.getByRole('button', { name: /Explain/ }))
  const pop = screen.getByRole('dialog')
  expect(container.contains(pop)).toBe(false)
  expect(pop.parentElement).toBe(document.body)
  expect(pop.style.position).toBe('fixed')
  fireEvent.mouseDown(pop)                       // clicking inside the popover keeps it open
  expect(screen.queryByRole('dialog')).toBeTruthy()
  fireEvent.mouseDown(document.body)
  expect(screen.queryByRole('dialog')).toBeNull()
})
