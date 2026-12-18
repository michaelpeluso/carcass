import { afterEach, expect, test, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { HoverTip } from './Tip'

afterEach(cleanup)

test('a hover box sits in the page body, fixed, beside the pointer, and follows it', () => {
  const { container } = render(<HoverTip tip="next fly"><button type="button">x</button></HoverTip>)
  const btn = screen.getByRole('button')
  expect(screen.queryByRole('tooltip')).toBeNull()
  fireEvent.mouseMove(btn, { clientX: 100, clientY: 200 })
  const tip = screen.getByRole('tooltip')
  expect(tip.textContent).toBe('next fly')
  expect(tip.parentElement).toBe(document.body)
  expect(container.contains(tip)).toBe(false)
  expect(tip.style.position).toBe('fixed')
  const left = tip.style.left
  fireEvent.mouseMove(btn, { clientX: 300, clientY: 220 })
  expect(screen.getByRole('tooltip').style.left).not.toBe(left)
  fireEvent.mouseLeave(btn)
  expect(screen.queryByRole('tooltip')).toBeNull()
})

test('keyboard focus shows the box and blur hides it', () => {
  render(<HoverTip tip="previous profile"><button type="button">x</button></HoverTip>)
  fireEvent.focus(screen.getByRole('button'))
  expect(screen.getByRole('tooltip').textContent).toBe('previous profile')
  fireEvent.blur(screen.getByRole('button'))
  expect(screen.queryByRole('tooltip')).toBeNull()
})

test("the child's own handlers still run", () => {
  const move = vi.fn()
  const focus = vi.fn()
  render(<HoverTip tip="t"><button type="button" onMouseMove={move} onFocus={focus}>x</button></HoverTip>)
  fireEvent.mouseMove(screen.getByRole('button'), { clientX: 1, clientY: 1 })
  fireEvent.focus(screen.getByRole('button'))
  expect(move).toHaveBeenCalled()
  expect(focus).toHaveBeenCalled()
})

test('works on a chart mark inside an svg', () => {
  const { container } = render(<svg><HoverTip tip="g = 1"><circle cx={5} cy={5} r={3} /></HoverTip></svg>)
  fireEvent.mouseMove(container.querySelector('circle')!, { clientX: 50, clientY: 50 })
  expect(screen.getByRole('tooltip').textContent).toBe('g = 1')
  expect(screen.getByRole('tooltip').parentElement).toBe(document.body)
})
