// A fly seen from above. Hers: where her signals come from. His: where his sensors sit, glowing with their spikes.
import { usePalette } from '../theme'

export interface Spot { id: string; x: number; y: number; label: string; level: number }

export default function BodyMap({ spots, tint }: { spots: Spot[]; tint: string }) {
  const palette = usePalette()
  return (
    <svg viewBox="0 0 120 150" style={{ width: '100%', maxWidth: 140, height: 'auto' }}>
      <g stroke={tint} strokeOpacity={0.6} fill="none" strokeWidth={1.2}>
        <ellipse cx={60} cy={28} rx={13} ry={11} />{/* head */}
        <ellipse cx={60} cy={55} rx={17} ry={16} />{/* thorax */}
        <ellipse cx={60} cy={98} rx={15} ry={28} />{/* abdomen */}
        <path d="M76 52 Q110 70 100 120 Q88 96 74 66" />{/* wings */}
        <path d="M44 52 Q10 70 20 120 Q32 96 46 66" />
        <path d="M45 48 L22 34 M75 48 L98 34 M44 58 L16 62 M76 58 L104 62 M46 66 L24 92 M74 66 L96 92" />{/* legs */}
        <path d="M54 18 L48 8 M66 18 L72 8" />{/* antennae */}
      </g>
      {spots.map((s, i) => (
        <g key={`${s.id}-${i}`}>
          <circle cx={s.x} cy={s.y} r={4 + 4 * s.level} fill={palette.groups[s.id]} fillOpacity={0.25 + 0.7 * s.level}
/>
        </g>
      ))}
    </svg>
  )
}

// Body positions (drawing coordinates) of each cue's source on her and its sensor on him.
export const HER_SPOTS: Record<string, [number, number][]> = {
  f_cells_fore: [[60, 98], [60, 55]],       // cuticle hydrocarbon 7,11-HD
  m_cells_fore: [[60, 110]],                // 7-T on the cuticle
  gr32a_grn: [[52, 90]],                    // bitter compounds tasted by Gr32a
  or67d_orn: [[60, 124]],                   // cVA transferred at mating
}
export const HIS_SPOTS: Record<string, [number, number][]> = {
  f_cells_fore: [[22, 34], [98, 34]],       // foreleg tarsi (ppk23 F cells)
  m_cells_fore: [[26, 38], [94, 38]],       // foreleg tarsi (M cells)
  gr32a_grn: [[60, 40], [18, 30]],          // proboscis and legs
  or67d_orn: [[48, 8], [72, 8]],            // antennae (Or67d)
}
