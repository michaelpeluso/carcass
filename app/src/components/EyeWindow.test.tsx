import { afterEach, expect, test } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import EyeWindow, { screenX } from './EyeWindow'

afterEach(cleanup)

test('the Illustration tab comes first; Model input says when there was no scene', () => {
  render(<EyeWindow scene={null} result={null} frame={0} />)
  expect(screen.getByRole('radio', { name: 'Illustration' }).getAttribute('aria-checked')).toBe('true')
  fireEvent.click(screen.getByRole('radio', { name: 'Model input' }))
  expect(screen.getByText(/No visual scene/)).toBeTruthy()
})

test('flyPose: none without vision; static in front; targets move outward on their side; a loom grows', async () => {
  const { flyPose } = await import('./HisView')
  expect(flyPose(null, 10, 0, 100)).toBeNull()
  expect(flyPose('empty', 99, 50, 100)).toEqual(flyPose('empty', 50, 50, 100))
  const r0 = flyPose('dot_right', 50, 50, 100)!, r1 = flyPose('dot_right', 99, 50, 100)!
  expect(r1.x).toBeGreaterThan(r0.x)
  const l0 = flyPose('dot_left', 50, 50, 100)!, l1 = flyPose('dot_left', 99, 50, 100)!
  expect(l1.x).toBeLessThan(l0.x)
  expect(flyPose('loom', 99, 50, 100)!.size).toBeGreaterThan(flyPose('loom', 60, 50, 100)!.size)
  expect(flyPose('dot_right', 10, 50, 100)).toEqual(r0)          // before touch she waits at her start
})

test('ommatidium spacing is measured from the view', async () => {
  const { spacingOf } = await import('./EyeWindow')
  expect(spacingOf({ x: [0, 13, 6.5, 100], y: [0, 0, 11.258, 0] })).toBeCloseTo(13, 3)
})

test('screenX: his front sits at the inner edges (left eye as is, right eye mirrored)', () => {
  expect(screenX('left', 390, 403)).toBe(390)
  expect(screenX('right', 390, 403)).toBe(13)
})
