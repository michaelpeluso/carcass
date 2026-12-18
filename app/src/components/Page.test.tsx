import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { BYLINE, PageHead, Rail, Sec } from './Page'

afterEach(cleanup)

const items = [{ id: 'a', k: '1', title: 'First part' }, { id: 'b', k: '2', title: 'Second part' }]

test('the rail lists each section with its number and marks the active one', () => {
  render(<Rail label="Contents" items={items} active="b" />)
  const links = screen.getAllByRole('link')
  expect(links.map((l) => l.textContent)).toEqual(['1First part', '2Second part'])
  expect(links[1].className).toContain('on')
  expect(links[0].className).not.toContain('on')
  expect(screen.getByRole('navigation', { name: 'Contents' })).toBeTruthy()
})

test('a rail link scrolls to its section', () => {
  const target = document.createElement('div')
  target.id = 'b'
  target.scrollIntoView = vi.fn()
  document.body.appendChild(target)
  render(<Rail label="Contents" items={items} active="a" />)
  fireEvent.click(screen.getByText('Second part'))
  expect(target.scrollIntoView).toHaveBeenCalled()
  target.remove()
})

test('the page head has a kicker, a title, an optional author line and a summary like an abstract', () => {
  const { container, rerender } = render(<PageHead kicker="Findings" title="Is it a reflex?" summary={<p>The summary.</p>} />)
  expect(container.querySelector('.kicker')!.textContent).toBe('Findings')
  expect(screen.getByRole('heading', { level: 1, name: 'Is it a reflex?' })).toBeTruthy()
  expect(container.querySelector('.abstract .lede')!.textContent).toBe('The summary.')
  expect(container.querySelector('.byline')).toBeNull()
  rerender(<PageHead kicker="Findings" title="Is it a reflex?" byline summary={<p>The summary.</p>} />)
  expect(container.querySelector('.byline')!.textContent).toBe(BYLINE)
})

test('a numbered section has its id, its number and an h2', () => {
  const { container } = render(<Sec id="s1" n="1" title="Circuit diagram" tags="H4 · H0"><p>Body</p></Sec>)
  const s = container.querySelector('section#s1.sec')!
  expect(s).toBeTruthy()
  expect(s.querySelector('.sh .n')!.textContent).toBe('1')
  expect(screen.getByRole('heading', { level: 2, name: 'Circuit diagram' })).toBeTruthy()
  expect(s.querySelector('.tags')!.textContent).toBe('H4 · H0')
})
