// The accuracy pass (2026-11-29): attributions corrected against the papers stay corrected.
import { expect, test } from 'vitest'
import { CLAIMS, HELP, ROLES } from './sources'

const claim = (id: string) => CLAIMS.find((c) => c.id === id)

test('vAB3 is Clowney et al. 2015\'s name; Kallman et al. 2015 call their F-cell nerve-cord class PPN1', () => {
  const c = claim(ROLES.vab3.claim!)!
  expect(c.paper).toBe('clowney2015')
  expect(c.text).toContain('PPN1')
  expect(ROLES.vab3.sentence).toContain('Clowney')
  for (const label of ['Female scent → go relay', 'Go relay → decision centre']) {
    const item = HELP.flow.items.find((i) => i.label === label)!
    expect(item.refs).toContainEqual({ paper: 'clowney2015' })
  }
})

test('the "not by smell alone" evidence is Clowney Fig. 5A-C and covers volatiles, cVA included', () => {
  const c = claim('clowney-cva')!
  expect(c.where).toContain('Fig. 5A-C')
  expect(c.text).not.toContain('cVA alone does not excite P1')
  expect(HELP.flow.items.find((i) => i.label.startsWith('cVA smell'))!.plain).not.toContain('cVA alone does not excite P1')
})
