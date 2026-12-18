# Carcass

What lies between sensing and acting when a male fruit fly decides whether to court? A simulation of the complete male
_Drosophila_ central nervous system (MaleCNS v1.0 connectome, 166,700 neurons) receives pheromone cues through its
sensory neurons and makes a yes/no courtship decision, read from its song neurons (pIP10, pMP2). It is compared with
real flies, with its wiring alone and with documented mechanisms added, and lesioned to probe the process behind the
decision. CS 6795 Cognitive Science, Georgia Tech, Fall 2026 (Computational Model track).

![The Carcass dashboard: a female's signals go in, the simulated male brain (140,027 placed neurons) lights up stage by stage, and his song neurons answer yes or no](results/report/screens/dashboard_dark.png)

*The localhost app's dashboard. A potential mate's pheromone signals drive the male's sensory neurons; spikes spread
through the whole simulated nervous system, from sensing to weighing to the decision cells (P1) to the song command
neurons, whose firing is his answer. The profiles are made up; the brain is real.*

| Mind of the fly | Circuit map |
|---|---|
| ![Mind of the fly: how the simulated decision compares with real flies, hypothesis by hypothesis](results/report/screens/mind_dark_crop.png) | ![Circuit map: the pathway from pheromone-sensing cells to the song neurons](results/report/screens/circuit_dark_crop.png) |
| One meeting, spike by spike | Main results: dopamine and silencing |
| ![One meeting: female-scent cells fire on contact, the decision cells (P1) follow, and the song command answers yes](app/public/home/encounter-instrument.png) | ![Song per tap for each partner, with the wiring alone and with dopamine, and after silencing P1 or the brake relay](app/public/home/results-instrument.png) |

The Python package keeps its original import name, `flytrap` (DEC-050).

## What is where

| Folder | Holds |
|---|---|
| [ledger/](ledger/) | Every model number with its source (`params.yaml`), every hand-made modelling choice (`scaffolds.yaml`) and every paper (`literature.yaml`) |
| [experiments/](experiments/) | The frozen experiment files and the calibration/test split, fixed before the runs they score (`ladder/FROZEN.yaml`, `ladder/split.yaml`, `ladder/outcomes.md`) |
| [src/flytrap/](src/flytrap/) | The simulator, in independent modules (below) |
| [scripts/](scripts/) | Scripts that run experiments and write results, by study phase (`c0` reachability, `c1` smoke run, `c2` the ladder and lesions, `vision`, `engine`, `app`, `report`) |
| [results/](results/) | Committed results: result tables (`results.parquet` + `manifest.json` per run) and their scored summaries |
| [app/](app/) | Carcass, the localhost app's front end (React + Vite) |
| [tests/](tests/) | Tests by module, plus `tests/project` (ledger and module-boundary checks) and `tests/integration` |

## How the study works

1. **Model.** Every MaleCNS neuron is a leaky integrate-and-fire point neuron; a connection's weight is its synapse
   count signed by the presynaptic transmitter (Shiu et al. 2024). Two engines share one interface: a Brian2 reference
   and a batched GPU engine that reproduces Brian2's spikes ([results/engine/](results/engine/)).
2. **Input and output.** Only sensory neurons are driven (Poisson spikes at measured rates): female- and
   male-pheromone foreleg cells, Gr32a taste cells and Or67d (cVA) smell cells. A trial is 500 ms of cues at rest,
   then a 500 ms "tap"; the answer is yes if the song neurons fire in the tap.
3. **Conditions.** Each lesion, stimulation or added mechanism is a named condition logged in the run's manifest, and
   each copies a published study (`ledger/scaffolds.yaml`). Mechanisms are added one at a time (the "ladder"):
   ambient activity, antennal-lobe electrical synapses, excitatory signs, and dopamine lowering P1's sensitivity to
   mAL inhibition (Zhang et al. 2018).
4. **Evaluation.** Known fly results are split into a calibration set and a held-out test set before any change
   (`experiments/ladder/split.yaml`); 200 seeds per cell, every seed reported; each hypothesis is read against an
   outcome table frozen before its runs (`experiments/ladder/outcomes.md`).

## Setup (Windows, Python 3.12)

Commands run from the repo root in Git Bash or PowerShell.

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -e ".[dev,app]"
cp .env.example .env                                  # neuPrint token: exploration only, not needed to run
```

Brian2's `cython` target needs a C++ compiler (Visual Studio's C++ tools). The GPU engine needs PyTorch's CUDA build
from PyTorch's own index (the study used one RTX 3060, 12 GB):

```bash
.venv/Scripts/python -m pip install torch --index-url https://download.pytorch.org/whl/cu128
.venv/Scripts/python -m pip install -e ".[dev,app,gpu]"
```

The app's front end needs Node.js (22 was used): `npm --prefix app install`.

## Data

```bash
.venv/Scripts/python -m flytrap.connectome.download     # MaleCNS v1.0 bulk tables, MD5-checked
.venv/Scripts/python -m flytrap.connectome.build        # neuron and edge tables, transmitter signs
```

Data lives in `data/` (git-ignored). Only the pinned MaleCNS v1.0 bulk tables are used; neuPrint is for exploration.

## Run the app

Two processes, each in its own terminal, both from the repo root:

```bash
.venv/Scripts/python scripts/app/serve.py    # 1. the API on http://127.0.0.1:8765 (data only: its "/" answers 404)
npm --prefix app run dev                     # 2. the page: open http://127.0.0.1:5173
```

Open **http://127.0.0.1:5173**; the page calls the API through Vite's proxy. Live meetings need the built tables and
the GPU.

Pages: Home, Dashboard (a meeting: her signals, his brain state and lesions as controls, his answer on a phone, the
brain's activity), Mind of the fly (each hypothesis against its frozen outcome table), Circuit map, Limitations &
scaffolds, Ledger, Sources. Saved rates and the Mind page read the committed results, so they work without a GPU.
See [app/README.md](app/README.md) and [src/flytrap/app/README.md](src/flytrap/app/README.md).

## Reproduce the results

```bash
.venv/Scripts/python scripts/c2/run_ladder.py calibration_m2_cva_da_fa   # one frozen file -> runs/c2/ladder/<file>/
.venv/Scripts/python scripts/c2/cva_checks.py --help                       # scored checks -> results/c2/final/
.venv/Scripts/python scripts/c2/decision_m2.py --set f1_da                 # H5 decision measures -> results/c2/decision_f1/
.venv/Scripts/python scripts/app/accuracy_check.py                         # recompute every number the app shows
.venv/Scripts/python scripts/report/make_figures.py                        # report figures -> results/report/figures/
```

The slide deck script (`scripts/report/make_deck.py`) needs the `report` extra and the course's slide template.

The runner refuses an experiment file whose digest differs from `experiments/ladder/FROZEN.yaml`. Each script's
docstring gives its inputs and options. A cell of 200 taps takes about a minute and a half on the RTX 3060 (0.39 s per
tap at batch 32).

Key results:

| File | What |
|---|---|
| [results/c2/final/checks.md](results/c2/final/checks.md) | Calibration, held-out and lesion items, scored |
| [results/c2/decision_f1/](results/c2/decision_f1/) | Signal-detection measures per chemical state (H5) |
| [results/c2/ladder_f1/](results/c2/ladder_f1/) | The result tables the final figures and the app read |
| [results/app/accuracy_check.md](results/app/accuracy_check.md) | Every number in the app recomputed from the tables and every claim checked against its paper |
| [results/app/dating_grid.md](results/app/dating_grid.md) | The dating page's saved grid (240 cells x 128 taps) and its trend checks |
| [results/app/llm_check.md](results/app/llm_check.md) | The dating page's chat model against labelled replies and the brain's readings (both checks failed; DEC-061) |
| [results/c0/](results/c0/) | Pathway reachability from each cue to the song neurons |
| [results/engine/gpu_validation.md](results/engine/gpu_validation.md) | GPU engine against Brian2 |

## Modules

Independent modules under `src/flytrap/`, wired together only through `core`; each has a README with its API.

| Module | What it does | May import |
|---|---|---|
| [core](src/flytrap/core/) | Paths, the parameter ledger, literature files, the plug-in registry, runner and manifests | nothing |
| [connectome](src/flytrap/connectome/) | MaleCNS tables, transmitter signs, named cell populations | core |
| [engine](src/flytrap/engine/) | The LIF model: Brian2 reference and batched engine; GPU code only in `engine/backends/` | core, connectome |
| [stimuli](src/flytrap/stimuli/) | Cue profiles as drive on sensory neurons | core, connectome |
| [conditions](src/flytrap/conditions/) | Baseline plus one change: lesions, shuffled wiring, added mechanisms | core, connectome |
| [readouts](src/flytrap/readouts/) | The yes/no song readout | core, connectome |
| [analysis](src/flytrap/analysis/) | Scores saved results against the frozen split; rule fits and signal-detection measures | core |
| [tools](src/flytrap/tools/) | Codebase map | core |
| [app](src/flytrap/app/) | The app's server: live meetings through the runner, saved rates, ledger pages | core, connectome, tools |

`tests/project/test_boundaries.py` fails if a module imports outside its row.

## Tests

```bash
.venv/Scripts/python -m pytest -q                  # everything (slow tests left out)
.venv/Scripts/python -m pytest -q tests/engine     # one module
.venv/Scripts/python -m pytest -q -m slow          # only the slow ones
npm --prefix app test                                # the front end
```

Tests that need the built connectome, a paper supplement or CUDA skip when it is absent. `tests/integration/<module>/`
runs a module with everything beneath it on the real ledger and built tables.
