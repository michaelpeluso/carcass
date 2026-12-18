# Phase 0.3 reachability: summary (2026-10-18)

Source: `scripts/c0/reachability.py`; full table in `reachability.md`.

This is a wiring statistic, not a simulation. It measures the column-normalised input fraction over up to 3 hops,
compared with 100 random same-size sensory groups. Results agree with all edges and with Berg et al. 2026's reliable
edges only (11 or more synapses).

## Go/no-go: go
Every cue group reaches P1, the song pC1 types (pC1_13/14) and the song descending neurons (pIP10, pMP2) within
3 hops. In each case the input fraction is above every one of the 100 random sensory groups (100th percentile). The
one weak exception is Gr32a → pC1_13/14 (81st–85th percentile). The wiring carries pheromone input to the decision
circuit.

## The routes match the literature
| Source | First relay (hop 1, share of the relay's input) | Literature |
|---|---|---|
| F cells (foreleg) | vAB3 24–30%, PPN1 1–2% | Clowney 2015 (ppk25+ → vAB3); Kallman 2015 and Tastekin 2026 (→ PPN1) |
| M cells (foreleg) | vAB3 13–16%, PPN1 2–3% | Tastekin 2026 (LgLG1 → PPN1) |
| Gr32a (LgAG1) | inhibits PPN1 by hop 3 (via AN05B023a) | Tastekin 2026 |
| Or67d (ORN_DA1) | reaches P1 without PPN1; mAL input weak | Clowney 2015 (DA1 → lateral horn, not via mAL) |

## The baseline's signs are inverted for the pheromone pathways (ISS-003)
Signed 3-hop influence on P1, using baseline signs:
- **F cells (female cue): net −.** Their output and vAB3's are glutamate, which counts as inhibitory.
- **M cells (male cue): net +.**
- **Or67d (cVA): net +.**

Real flies are the opposite: female pheromones excite P1, and male pheromones and cVA inhibit it (Clowney 2015,
Figs. 1 and 6). So the wiring-alone baseline is expected to fail H0's calibration. The documented fix is ISS-003.
Signed multi-hop propagation is a crude proxy; the simulation in Phase 2 is the real test.
