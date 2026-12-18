// Left and right centroids of each study group's placed somas (MaleCNS somaSide), in the layout's own xyz (the space
// Brain3D draws). A side with no placed member is null: the sensory groups have no soma in the CNS, and vAB3 has 5 of
// its 6 placed. Midline ("M") members count toward both sides. A display computation over the layout, not the model.
import type { GroupId } from './sources'
import type { Layout } from './types'

export type Vec3 = [number, number, number]
export type SideCentroids = { L: Vec3 | null; R: Vec3 | null }

export const GROUP_IDS: GroupId[] = ['f_cells_fore', 'm_cells_fore', 'gr32a_grn', 'or67d_orn', 'vab3', 'mal', 'p1',
  'song_dn', 'lc10a', 'lplc2']

export function groupCentroids(layout: Layout): Record<GroupId, SideCentroids> {
  const sum: Record<string, { L: number[]; R: number[] }> = {}
  for (const g of GROUP_IDS) sum[g] = { L: [0, 0, 0, 0], R: [0, 0, 0, 0] }
  layout.group.forEach((g, i) => {
    const acc = sum[g]
    if (!acc) return
    const s = layout.side[i]
    const sides: ('L' | 'R')[] = s === 'M' ? ['L', 'R'] : s === 'L' || s === 'R' ? [s] : []
    for (const side of sides) {
      const a = acc[side]
      a[0] += layout.xyz[3 * i]; a[1] += layout.xyz[3 * i + 1]; a[2] += layout.xyz[3 * i + 2]; a[3] += 1
    }
  })
  const mean = (a: number[]): Vec3 | null => (a[3] ? [a[0] / a[3], a[1] / a[3], a[2] / a[3]] : null)
  return Object.fromEntries(GROUP_IDS.map((g) => [g, { L: mean(sum[g].L), R: mean(sum[g].R) }])) as
    Record<GroupId, SideCentroids>
}
