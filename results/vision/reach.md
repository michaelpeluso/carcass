# Reach test (DEC-027 gate; DEC-046)

Runs: `C:\Users\HP\OneDrive\Desktop\_\College\Georga Tech\CS 6795 - Cognitive Science\code\flytrap\runs\c2\ladder/reach_vision` (F1 wiring alone, ambient, no cue, 200 taps per scene). One-sided Mann-Whitney, each scene above the empty scene, alpha 0.05. Descriptive.

## Means per tap

| scene | lc10a_left_spikes | lc10a_right_spikes | lc4_right_spikes | lplc2_right_spikes | giant_fibre_spikes | p1_spikes | song_dn_spikes | yes | already_singing |
|---|---|---|---|---|---|---|---|---|---|
| dot_left@10 | 0 | 0 | 0 | 0 | 0 | 0 | 0.01 | 0.01 | 0.005 |
| dot_left@200 | 38.155 | 0.45 | 20.81 | 46.255 | 0.015 | 0 | 0 | 0 | 0.005 |
| dot_right@10 | 0 | 0 | 1.795 | 0 | 0 | 0 | 0.01 | 0.01 | 0.005 |
| dot_right@200 | 1.385 | 46.88 | 167.855 | 304.795 | 0.575 | 0 | 0 | 0 | 0.005 |
| empty | 0 | 0 | 0 | 0 | 0 | 0 | 0.01 | 0.01 | 0.005 |
| loom@10 | 0 | 0 | 2.69 | 7.535 | 0 | 0 | 0.01 | 0.01 | 0.005 |
| loom@200 | 0 | 55.35 | 283.34 | 536.73 | 22.33 | 0.94 | 0 | 0 | 0.005 |

## Tests

| Scene | Cell | Scene mean | Empty mean | p | Above empty |
|---|---|---|---|---|---|
| dot_left@10 | lc10a_left_spikes | 0.000 | 0.000 | 1 | no |
| dot_left@200 | lc10a_left_spikes | 38.155 | 0.000 | 7.9e-77 | yes |
| dot_right@10 | lc10a_right_spikes | 0.000 | 0.000 | 1 | no |
| dot_right@200 | lc10a_right_spikes | 46.880 | 0.000 | 8.3e-77 | yes |
| loom@10 | lc4_right_spikes | 2.690 | 0.000 | 8.1e-71 | yes |
| loom@10 | lplc2_right_spikes | 7.535 | 0.000 | 5.8e-77 | yes |
| loom@10 | giant_fibre_spikes | 0.000 | 0.000 | 1 | no |
| loom@200 | lc4_right_spikes | 283.340 | 0.000 | 9.7e-77 | yes |
| loom@200 | lplc2_right_spikes | 536.730 | 0.000 | 1e-76 | yes |
| loom@200 | giant_fibre_spikes | 22.330 | 0.000 | 7.4e-77 | yes |

**Gate:** passes: the right dot raises right LC10a above the empty scene at one gain at least.
