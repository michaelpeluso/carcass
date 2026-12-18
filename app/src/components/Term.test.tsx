import { afterEach, expect, test, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { Glossed, NoGloss, T } from './Term'
import { PageHead } from './Page'
import { useApp } from '../store'

afterEach(() => { cleanup(); useApp.getState().reset(); vi.restoreAllMocks() })

const marks = (id?: string) => [...document.querySelectorAll(id ? `[data-term="${id}"]` : '[data-term]')]

test('each glossary word is marked once per page, at its first use', () => {
  render(<Glossed><p>A tap, then a tap.</p><p>Tap again.</p></Glossed>)
  expect(marks('tap')).toHaveLength(1)
  expect(marks('tap')[0].textContent).toBe('tap')
  expect(marks('tap')[0].closest('p')!.textContent).toBe('A tap, then a tap.')
})

test('no marks in headings, links, buttons or code', () => {
  render(<Glossed><h2>Tap</h2><a href="#x">tap</a><button type="button">tap</button><code>tap</code><p>tap</p></Glossed>)
  expect(marks('tap')).toHaveLength(1)
  expect(marks('tap')[0].parentElement!.tagName).toBe('P')
})

test('a hand mark counts as the first use', () => {
  render(<Glossed><p>The shift in <T id="criterion">c</T> is small.</p><p>The criterion moved.</p></Glossed>)
  expect(marks('criterion')).toHaveLength(1)
  expect(marks('criterion')[0].textContent).toBe('c')
})

test('NoGloss text is not marked and does not use up the word', () => {
  render(<Glossed><p><NoGloss>tap</NoGloss></p><p>one tap</p></Glossed>)
  expect(marks('tap')).toHaveLength(1)
  expect(marks('tap')[0].closest('p')!.textContent).toBe('one tap')
})

test("the page head's summary is walked", () => {
  render(<Glossed><PageHead kicker="K" title="Title" summary={<p>Each tap counts.</p>} /><p>tap</p></Glossed>)
  expect(marks('tap')).toHaveLength(1)
  expect(marks('tap')[0].closest('.abstract')).toBeTruthy()
})

test('a re-render with more text still marks each word once', () => {
  const { rerender } = render(<Glossed><p>tap</p></Glossed>)
  rerender(<Glossed><p>tap</p><p>tap and dopamine</p></Glossed>)
  expect(marks('tap')).toHaveLength(1)
  expect(marks('dopamine')).toHaveLength(1)
})

test('hover shows the term and its definition beside the pointer; click opens the Glossary at it', () => {
  render(<Glossed><p>one tap</p></Glossed>)
  const m = marks('tap')[0]
  fireEvent.mouseMove(m, { clientX: 40, clientY: 40 })
  const tip = screen.getByRole('tooltip')
  expect(tip.querySelector('b')!.textContent).toBe('Tap')
  expect(tip.textContent).not.toMatch(/Click/)
  fireEvent.click(m)
  expect(useApp.getState().glossary).toMatchObject({ open: true, focus: 'tap' })
})

test('Enter on a focused mark opens the Glossary too', () => {
  render(<p><T id="dopamine">dopamine</T></p>)
  fireEvent.keyDown(marks('dopamine')[0], { key: 'Enter' })
  expect(useApp.getState().glossary).toMatchObject({ open: true, focus: 'dopamine' })
})

test('an unknown id renders its text plain', () => {
  render(<p><T id="nope">word</T></p>)
  expect(marks()).toHaveLength(0)
  expect(screen.getByText('word')).toBeTruthy()
})

test('no React warnings while marking lists', () => {
  const err = vi.spyOn(console, 'error')
  render(<Glossed><ul>{['tap', 'song', 'tap'].map((w, i) => <li key={i}>a {w}</li>)}</ul><p>x <b>tap</b> y</p></Glossed>)
  expect(err).not.toHaveBeenCalled()
})
