// Shared pieces of the Mind page's figures: scales, ticks, the Wilson interval, the normal CDF and plain labels.
// Colours come only from the theme's CSS variables, so both page styles work.

export const C = {
  text: 'var(--text)', muted: 'var(--muted)', line: 'var(--line)', panel: 'var(--panel)', panel2: 'var(--panel-2)',
  da: 'var(--accent)', wire: 'var(--warn)', yes: 'var(--yes)', no: 'var(--no)', weak: 'var(--accent-weak)',
}

export const scale = (d0: number, d1: number, r0: number, r1: number) => (v: number) => r0 + (r1 - r0) * (v - d0) / (d1 - d0)

export function ticks(from: number, to: number, step: number): number[] {
  const out: number[] = []
  for (let v = from; v <= to + step / 1e6; v += step) out.push(Math.round(v * 1e6) / 1e6)
  return out
}

export const pct = (v: number) => `${(v * 100).toFixed(v < 0.1 ? 1 : 0)}%`

/** Plain labels for the study's profiles and cue groups (plain first, as the app does everywhere). */
export const PROFILE_LABEL: Record<string, string> = {
  virgin_female: 'Virgin female', or67d_female: 'cVA-scented female', mated_female: 'Mated female', male: 'Male',
  no_cue: 'No partner',
}
export const PROFILES = ['virgin_female', 'or67d_female', 'mated_female', 'male', 'no_cue']
export const CUE_SHORT: Record<string, string> = { f_cells_fore: 'F', m_cells_fore: 'M', gr32a_grn: 'G', or67d_orn: 'O' }
export const CUE_LABEL: Record<string, string> = {
  f_cells_fore: 'female taste', m_cells_fore: 'male taste', gr32a_grn: 'Gr32a', or67d_orn: 'Or67d (cVA)',
}
export const cuesOf = (combo: string) => combo.replace(/^combo:/, '').split('+')
export const shortOf = (combo: string) => cuesOf(combo).map((c) => CUE_SHORT[c] ?? c).join('')

export function Grid({ x0, x1, y, values, fmt }: { x0: number; x1: number; y: (v: number) => number; values: number[];
  fmt: (v: number) => string }) {
  return (
    <g>
      {values.map((v) => (
        <g key={v}>
          <line x1={x0} x2={x1} y1={y(v)} y2={y(v)} stroke={C.line} strokeDasharray={v ? '2 3' : undefined} />
          <text x={x0 - 6} y={y(v) + 3} textAnchor="end" className="tk">{fmt(v)}</text>
        </g>
      ))}
    </g>
  )
}

export function VGrid({ y0, y1, x, values, fmt }: { y0: number; y1: number; x: (v: number) => number; values: number[];
  fmt: (v: number) => string }) {
  return (
    <g>
      {values.map((v) => (
        <g key={v}>
          <line x1={x(v)} x2={x(v)} y1={y0} y2={y1} stroke={C.line} strokeDasharray={v ? '2 3' : undefined} />
          <text x={x(v)} y={y1 + 14} textAnchor="middle" className="tk">{fmt(v)}</text>
        </g>
      ))}
    </g>
  )
}
