import { render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import Module from './Module'

test('a module plate shows its code, title, subtitle and exactly one ?', () => {
  render(<Module id="m1" code="OUT·2" title="Go vs brake" sub="vAB3 vs mAL" help="goBrake"><p>body</p></Module>)
  expect(screen.getByText('OUT·2')).toBeTruthy()
  expect(screen.getByRole('heading', { name: /Go vs brake/ })).toBeTruthy()
  expect(screen.getByText('vAB3 vs mAL')).toBeTruthy()
  expect(screen.getAllByRole('button', { name: /Explain/ })).toHaveLength(1)
  expect(screen.getByText('body').closest('.mb')).toBeTruthy()
})
