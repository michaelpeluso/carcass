# cVA fit items, edge_gain_exc:cva_bypass = 0.25 (post-test-set, DEC-032)

M2 tables + gap_junctions:antennal_lobe=0, sign_excitatory:f_cells_fore+vab3=None, edge_gain:mal->p1=0.138, edge_gain_exc:cva_bypass=0.25; DA1-PN drive 150 Hz; 200 taps per cell.

| item | result | point | base yes/n | case yes/n | already singing (base, case) | P1 means (none, DA1, virgin, virgin+DA1) |
|---|---|---|---|---|---|---|
| F1 | pass | 1 | [90, 195] | [0, 199] | [5, 1] | - |
| F2 | pass | 1 | [90, 195] | [0, 199] | [5, 1] | - |
| F3 | cant_tell | None | - | - | [[2, 198], [1, 198]] | - |
| F4 | cant_tell | None | - | - | [[2, 198], [1, 198]] | - |
| F5 | pass | 1 | - | - | - | [0.0, 0.35, 61.29, 43.66] |

All pass: False. Run at `06d7e64` with uncommitted changes.
