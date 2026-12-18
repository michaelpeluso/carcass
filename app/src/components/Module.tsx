// A round-10 module plate (plans/2026-11-28-round10-plan.md): a figure code, a title, a one-line subtitle and the
// panel's one "?", over a body that fills the rest of the plate, so plates shrink with the window instead of
// overflowing it.
import type { ReactNode } from 'react'
import type { PanelId } from '../sources'
import PanelHelp from './PanelHelp'

export default function Module({ id, code, title, sub, help, children }: { id?: string; code: string; title: string;
  sub?: ReactNode; help: PanelId; children: ReactNode }) {
  return (
    <section className="mod" id={id}>
      <div className="mh">
        <span className="code">{code}</span>
        <h3 className="mt">{title}</h3>
        <PanelHelp panel={help} />
        {sub !== undefined && <span className="ms">{sub}</span>}
      </div>
      <div className="mb">{children}</div>
    </section>
  )
}
