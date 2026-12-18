"""Home Figs. 2, 4, 5 and 6 in the Home style (figstyle.py), each in both page styles.

- encounter: one live meeting drawn from the running app server, the study's standard partner (the female pheromone at
  its top level) and the fitted dopamine state from /api/knobs, as Fig. 1 (make_home_figure.py); the first seed from 0
  whose answer is yes. Spikes per frame of the female-scent taste cells, P1 and the song command neurons.
- neuron: one model neuron integrated with the model's own equations and ledger values (lif.*, and the MaleCNS weight
  per synapse the model runs with). Its input spikes are an illustration, and the caption says so.
- levels: Marr's three levels as the Home page's cognitive-science section uses them. Text only.
- results: song per tap from the saved results (flytrap.app.mind.mind_payload over saved_rates), as the Findings
  page reads them: H0's calibration cells (wiring alone and with dopamine) and H2's silencing cells (point 1).

Only the encounter needs the server; the rest are drawn offline.

    .venv/Scripts/python scripts/app/make_home_figures.py --only neuron --only levels --only results
    .venv/Scripts/python scripts/app/serve.py               # in another terminal, for the encounter
    .venv/Scripts/python scripts/app/make_home_figures.py --only encounter
    # -> app/public/home/{encounter,neuron,levels,results}-{journal,instrument}.png, results/app/home_figures.json
"""
import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).parent))
import figstyle as fs  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

from flytrap.core import params  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "app" / "public" / "home"
META = ROOT / "results" / "app" / "home_figures.json"
API = "http://localhost:8765/api/"
FIGURES = ("encounter", "neuron", "levels", "results")

# Illustration only, not a model number: the input spike times of the model-neuron figure (a weak burst that does not
# reach threshold, then a strong one that does) and the synapses each input spike stands for.
NEURON_INPUTS = sorted(np.concatenate([np.random.default_rng(3).uniform(20, 120, 6),
                                       np.random.default_rng(4).uniform(150, 260, 28)]).tolist())
NEURON_SYN_PER_INPUT = 52
NEURON_T_END = 300.0

# The saved cells the results figure reads (as the Findings page): H0 calibration with and without dopamine, and the
# H2 silencing run set at its cue point 1.
H0_FILES = {"dopamine": "calibration_m2_cva_da_fa", "wiring": "calibration_m2_cva_fa"}
H2_FILE, POINT = "h2_lesions_m2_da_cva_f1", 1
H0_PROFILES = ["virgin_female", "or67d_female", "mated_female", "male", "no_cue"]
H0_LABELS = ["Virgin\nfemale", "Female\nwith cVA", "Mated\nfemale", "Male", "No\npartner"]
H2_PROFILES, H2_LABELS = ["virgin_female", "male"], ["Virgin\nfemale", "Male"]
H2_CONDITIONS = [("baseline", "intact, with dopamine"), ("lesion:p1", "P1 silenced"),
                 ("lesion:mal", "brake relay silenced")]
MAX_SEEDS = 50


def lif_trace(inputs_ms: list[float], syn_per_input: int, t_end_ms: float, dt_ms: float = 0.05
              ) -> tuple[np.ndarray, np.ndarray, list[float]]:
    """One model neuron: dv/dt = (x - (v - v_rest)) / tau_membrane, dx/dt = -x / tau_syn; each input adds
    syn_per_input weights to x; a spike when v > v_threshold, then v = v_reset and x = 0. For t_refractory after a spike
    v and x are held and an arriving input is lost, as in the engine (Brian2's "unless refractory")."""
    v_rest, v_th, v_reset = (params.get(f"lif.{k}") for k in ("v_rest", "v_threshold", "v_reset"))
    tau, tau_syn, t_ref = (params.get(f"lif.{k}") for k in ("tau_membrane", "tau_syn", "t_refractory"))
    w = syn_per_input * params.get("malecns_calibration.w_syn_malecns")
    t = np.arange(0.0, t_end_ms, dt_ms)
    v_out = np.empty_like(t)
    pending, k = sorted(inputs_ms), 0
    v, x, held_until, spikes = v_rest, 0.0, -1.0, []
    for i, now in enumerate(t):
        refractory = now < held_until
        while k < len(pending) and pending[k] <= now:
            x += 0.0 if refractory else w
            k += 1
        if not refractory:
            v += dt_ms * (x - (v - v_rest)) / tau
            x -= dt_ms * x / tau_syn
            if v > v_th:
                spikes.append(float(now))
                v, x, held_until = v_reset, 0.0, now + t_ref
        v_out[i] = v
    return t, v_out, spikes


def results_cells(payload: dict) -> dict:
    """{"h0": {(profile, state): (yes, lo, hi)}, "h2": {(condition, profile): (yes, lo, hi)}} for the cells drawn."""
    def triple(c):
        return c["yes"], c["ci_low"], c["ci_high"]
    h0 = {(c["profile"], c["state"]): triple(c) for c in payload["h0"]["cells"]
          if H0_FILES.get(c["state"]) == c["file"] and c["condition"] == "baseline" and c["point"] == POINT}
    h2 = {(c["condition"], c["profile"]): triple(c) for c in payload["h2"]["cells"]
          if c["file"] == H2_FILE and c["point"] == POINT}
    for key in [(p, s) for p in H0_PROFILES for s in H0_FILES]:
        if key not in h0:
            raise KeyError(f"h0 cell {key} missing from the saved results")
    for key in [(c, p) for c, _ in H2_CONDITIONS for p in H2_PROFILES]:
        if key not in h2:
            raise KeyError(f"h2 cell {key} missing from the saved results")
    return {"h0": h0, "h2": h2}


def first_yes_seed(run: Callable[[int], dict], max_seeds: int = MAX_SEEDS) -> tuple[int, dict]:
    """The first seed from 0 whose encounter answers yes; never a drawn stand-in."""
    for seed in range(max_seeds):
        out = run(seed)
        if out.get("yes"):
            return seed, out
    raise RuntimeError(f"no yes in seeds 0-{max_seeds - 1}; the encounter figure is not drawn")


def _get(path: str):
    with urllib.request.urlopen(API + path) as r:
        return json.load(r)


def _post(path: str, body: dict):
    req = urllib.request.Request(API + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def draw_encounter(meta: dict) -> None:
    try:
        knobs = _get("knobs")
    except (urllib.error.URLError, ConnectionError):
        print("start the app server (scripts/app/serve.py) to draw the encounter", file=sys.stderr)
        raise SystemExit(1)
    gain = next(k for k in knobs["state"] if k["id"] == "dopamine_gain")["fitted"]
    level = next(c for c in knobs["cues"] if c["id"] == "f_cells_fore")["levels"][-1]
    seed, run = first_yes_seed(lambda s: _post("encounter", {"state": {"dopamine_gain": gain},
                                                             "cues": {"f_cells_fore": level}, "seed": s}))
    frame, pre = run["frame_ms"], run["pre_frames"] * run["frame_ms"]
    rows = [("f_cells_fore", "Female-scent\ntaste cells"), ("p1", "Decision centre\n(P1)"),
            ("song_dn", "Song command")]
    for style in fs.STYLES:
        s = fs.STYLES[style]
        fig = fs.new_figure(style, 2.2)
        ax = fig.add_axes((0.2, 0.2, 0.68, 0.66))
        t = np.arange(run["n_frames"]) * frame
        end = t[-1] + frame
        ax.axvspan(pre, end, color=s["accent"], alpha=0.08, lw=0)
        ax.axvline(pre, color=s["muted"], lw=fs.LW_AX, ls=(0, (3, 3)))
        ax.text(pre / 2, 3.15, "before contact", ha="center", color=s["muted"], fontsize=8)
        ax.text((pre + end) / 2, 3.15, "tap: the decision window", ha="center", color=s["accent"], fontsize=8)
        for i, (g, label) in enumerate(rows):
            y0 = 2 - i
            c = np.asarray(run["groups"][g], dtype=float)
            top = c.max() or 1.0
            ax.fill_between(t, y0, y0 + 0.8 * c / top, step="post", color=s["groups"][g], lw=0)
            ax.text(-12, y0 + 0.35, label, ha="right", va="center", fontsize=8)
            ax.text(end + 8, y0 + 0.35, f"peak {int(top)} spike{'' if top == 1 else 's'}",ha="left", va="center", color=s["muted"], fontsize=7)
        onset = pre + run["song_onset_ms"]
        ax.text(onset + 20, 0.35, "yes", ha="left", va="center", color=s["groups"]["song_dn"], fontweight="bold")
        ax.set_xlim(0, end); ax.set_ylim(-0.05, 3.4); ax.set_yticks([]); ax.spines["left"].set_visible(False)
        ax.set_xlabel(f"time in one encounter (ms), spikes per {frame:g} ms")
        fs.save(fig, OUT / f"encounter-{style}.png", style)
    meta["encounter"] = {"seed": seed, "dopamine_gain": gain, "f_cells_fore_level": level,
                         "song_onset_ms": run["song_onset_ms"],
                         "manifest": Path(run["manifest"]).name if run.get("manifest") else None}


def draw_neuron(meta: dict) -> None:
    t, v, spikes = lif_trace(NEURON_INPUTS, NEURON_SYN_PER_INPUT, NEURON_T_END)
    v_rest, v_th = params.get("lif.v_rest"), params.get("lif.v_threshold")
    gaps = np.diff(NEURON_INPUTS)
    quiet = NEURON_INPUTS[int(gaps.argmax())] + gaps.max() / 3      # in the quiet gap between the bursts
    for style in fs.STYLES:
        s = fs.STYLES[style]
        fig = fs.new_figure(style, 2.3)
        a0, a1 = fig.subplots(2, 1, sharex=True, gridspec_kw={"height_ratios": [1, 4], "hspace": 0.1, "left": 0.14,
                                                              "right": 0.97, "bottom": 0.18, "top": 0.95})
        a0.vlines(NEURON_INPUTS, 0, 1, color=s["muted"], lw=fs.LW_AX); a0.set_yticks([])
        for side in ("left", "bottom"):
            a0.spines[side].set_visible(False)
        a0.tick_params(bottom=False)
        a0.text(-6, 0.5, "input spikes", ha="right", va="center", fontsize=8)
        a1.plot(t, v, color=s["accent"])
        a1.vlines(spikes, v_th, v_th + 6, color=s["accent"], lw=fs.LW)
        a1.axhline(v_th, color=s["muted"], lw=fs.LW_AX, ls=(0, (3, 3)))
        a1.axhline(v_rest, color=s["muted"], lw=fs.LW_AX, ls=(0, (3, 3)))
        a1.text(NEURON_T_END - 2, v_th + 0.3, "threshold", ha="right", va="bottom", color=s["muted"], fontsize=8)
        a1.text(NEURON_T_END - 2, v_rest - 0.4, "rest", ha="right", va="top", color=s["muted"], fontsize=8)
        a1.annotate("charge leaks away", (quiet, v[np.searchsorted(t, quiet)]), (quiet - 70, v_th + 3), fontsize=8,
                    arrowprops={"arrowstyle": "-", "lw": fs.LW_AX, "color": s["muted"]})
        a1.annotate("spike, then reset", (spikes[0], v_th + 5.8), (spikes[0] - 75, v_th + 5.6), fontsize=8,
                    va="center", arrowprops={"arrowstyle": "-", "lw": fs.LW_AX, "color": s["muted"]})
        a1.set_ylabel("voltage (mV)"); a1.set_xlabel("time (ms)"); a1.set_ylim(v_rest - 1.5, v_th + 7)
        fs.save(fig, OUT / f"neuron-{style}.png", style)
    meta["neuron"] = {"ledger": ["lif.v_rest", "lif.v_threshold", "lif.v_reset", "lif.tau_membrane", "lif.tau_syn",
                                 "lif.t_refractory", "malecns_calibration.w_syn_malecns"],
                      "inputs": "illustration", "spikes_ms": spikes}


LEVELS = [("Computational", "What problem does the fly solve?", "Court virgin females, not males or mated females."),
          ("Algorithmic", "Which steps turn cues into a yes or a no?",
           "This study's claims. Lesions and conflicting cues test it."),
          ("Implementation", "What physical system carries it out?",
           "The connectome: 166,700 neurons and their synapses.")]


def draw_levels(meta: dict) -> None:
    for style in fs.STYLES:
        s = fs.STYLES[style]
        fig = fs.new_figure(style, 2.0)
        ax = fig.add_axes((0.01, 0.02, 0.98, 0.96)); ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(0, 3.3)
        for i, (level, question, answer) in enumerate(LEVELS):
            y, on = 2.25 - i * 1.05, i == 1
            ax.add_patch(FancyBboxPatch((0.05, y), 9.9, 0.85, boxstyle="square,pad=0", fc=s["accent"] if on else s["bg"],
                                        alpha=0.08 if on else 1, ec="none"))
            ax.add_patch(FancyBboxPatch((0.05, y), 9.9, 0.85, boxstyle="square,pad=0", fc="none",
                                        ec=s["accent"] if on else s["edge"], lw=fs.LW if on else fs.LW_AX))
            ax.text(0.25, y + 0.425, level, va="center", fontweight="bold", color=s["accent"] if on else s["ink"])
            ax.text(2.7, y + 0.6, question, va="center", color=s["muted"], fontsize=8)
            ax.text(2.7, y + 0.27, answer, va="center", color=s["accent"] if on else s["ink"])
        fs.save(fig, OUT / f"levels-{style}.png", style)
    meta["levels"] = {"data": "none (text)"}


def _bars(ax, groups, series, value, colours, names, ink):
    width = 0.8 / len(series)
    for j, (key, colour, name) in enumerate(zip(series, colours, names)):
        for i, g in enumerate(groups):
            yes, lo, hi = value(g, key)
            x = i + (j - (len(series) - 1) / 2) * width
            ax.bar(x, 100 * yes, width * 0.92, color=colour, label=name if i == 0 else None)
            ax.vlines(x, 100 * lo, 100 * hi, color=ink, lw=fs.LW_AX)
    ax.set_xticks(range(len(groups))); ax.grid(axis="y"); ax.tick_params(axis="x", length=0)


def draw_results(meta: dict) -> None:
    from flytrap.app.mind import mind_payload
    from flytrap.app.saved import saved_rates
    cells = results_cells(mind_payload(saved_rates()))
    for style in fs.STYLES:
        s = fs.STYLES[style]
        silencing = [s["accent"], fs.mix(s["groups"]["p1"], s["bg"], 0.3), s["groups"]["mal"]]   # Circuit colours
        fig = fs.new_figure(style, 2.4)
        a, b = fig.subplots(1, 2, gridspec_kw={"width_ratios": [5, 3.7], "wspace": 0.28, "left": 0.08,
                                               "right": 0.84, "bottom": 0.2, "top": 0.88})
        _bars(a, H0_PROFILES, ["wiring", "dopamine"], lambda g, k: cells["h0"][(g, k)], [s["edge"], s["accent"]],
              ["wiring alone", "plus dopamine"], s["ink"])
        a.set_xticklabels(H0_LABELS, fontsize=7.5); a.set_ylabel("song per tap (%)"); a.set_ylim(0, 60)
        a.legend(loc="upper right"); a.set_title("Wiring alone and with dopamine", loc="left")
        _bars(b, H2_PROFILES, [c for c, _ in H2_CONDITIONS], lambda g, k: cells["h2"][(k, g)], silencing,
              [n for _, n in H2_CONDITIONS], s["ink"])
        b.set_xticklabels(H2_LABELS, fontsize=7.5); b.set_ylabel("song per tap (%)"); b.set_ylim(0, 100)
        b.legend(loc="upper right", bbox_to_anchor=(1.32, 0.7), handlelength=1.0, fontsize=7.5)
        b.set_title("Silencing one group", loc="left")
        fs.save(fig, OUT / f"results-{style}.png", style)
    meta["results"] = {"h0_files": H0_FILES, "h2_file": H2_FILE, "point": POINT,
                       "cells": {k: {"|".join(c): v for c, v in d.items()} for k, d in cells.items()}}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", action="append", choices=FIGURES)
    chosen = ap.parse_args().only or list(FIGURES)
    meta = json.loads(META.read_text(encoding="utf-8")) if META.exists() else {}
    for name in FIGURES:
        if name in chosen:
            {"encounter": draw_encounter, "neuron": draw_neuron, "levels": draw_levels, "results": draw_results}[name](meta)
    META.parent.mkdir(parents=True, exist_ok=True)
    META.write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print("drew", ", ".join(chosen), "->", OUT)


if __name__ == "__main__":
    main()
