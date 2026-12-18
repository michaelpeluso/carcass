"""Figure 1 of the Home page (DEC-051): one recorded meeting drawn on the whole male CNS. Descriptive, from data only.

Asks the running app server for the brain layout (cell-body positions of every placed neuron, MaleCNS v1.0) and for
one live meeting: the study's standard partner (the female pheromone at its top level), the fitted dopamine state,
seed 0, both read from /api/knobs, so no number is chosen here. Every placed cell body is drawn faintly; those that
spiked at least once in the meeting are drawn bright, sized by spike count; the decision circuit (brake relay mAL,
P1, song command, go relay vAB3) is marked. Sensory neurons have no cell body in the CNS, so they cannot be shown.

    .venv/Scripts/python scripts/app/serve.py          # in another terminal, if the server is not running
    .venv/Scripts/python scripts/app/make_home_figure.py
    # -> app/public/home/meeting-{instrument,journal}.png, results/app/home_figure.json (run manifest, counts)
"""
import collections
import json
import urllib.request
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
API = "http://localhost:8765/api/"
OUT = ROOT / "app" / "public" / "home"
META = ROOT / "results" / "app" / "home_figure.json"

# Page colours of the two styles (app/src/theme.css, theme.ts): background, every cell, fired cells, then the circuit.
STYLES = {
    "instrument": {"bg": "#1e2227", "cell": "#4a525d", "fired": "#f1e7cf",
                   "groups": {"mal": "#e66767", "p1": "#78a6d4", "song_dn": "#2fc02f", "vab3": "#a99ff0"}},
    "journal": {"bg": "#f1f0ec", "cell": "#b4b8bd", "fired": "#2b2f35",
                "groups": {"mal": "#c42f2e", "p1": "#24518f", "song_dn": "#008300", "vab3": "#6250d6"}},
}


def get(path: str):
    with urllib.request.urlopen(API + path) as r:
        return json.load(r)


def post(path: str, body: dict):
    req = urllib.request.Request(API + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def main() -> None:
    knobs = get("knobs")
    gain = next(k for k in knobs["state"] if k["id"] == "dopamine_gain")["fitted"]
    f_top = next(c for c in knobs["cues"] if c["id"] == "f_cells_fore")["levels"][-1]
    run = post("encounter", {"state": {"dopamine_gain": gain}, "cues": {"f_cells_fore": f_top}, "seed": 0})
    lay = get("layout")

    xyz = np.asarray(lay["xyz"], dtype=float).reshape(-1, 3)
    x, y = xyz[:, 0], -xyz[:, 2]                      # front view: left-right across, brain above the nerve cord
    pos = {n: i for i, n in enumerate(lay["idx"])}
    spikes = collections.Counter()
    for n, c in zip(run["frames"]["neuron"], run["frames"]["count"]):
        spikes[n] += c
    fired = np.array([pos[n] for n in spikes if n in pos], dtype=int)
    w = np.array([spikes[lay["idx"][i]] for i in fired])
    order = np.argsort(w)

    OUT.mkdir(parents=True, exist_ok=True)
    for name, st in STYLES.items():
        fig, ax = plt.subplots(figsize=(4.2, 5.6), dpi=240, facecolor=st["bg"])
        ax.set_facecolor(st["bg"]); ax.set_aspect("equal"); ax.axis("off")
        ax.scatter(x, y, s=0.25, c=st["cell"], linewidths=0, alpha=0.32)
        ax.scatter(x[fired][order], y[fired][order], s=0.35 + 0.6 * np.log1p(w[order]), c=st["fired"],
                   linewidths=0, alpha=0.6)
        for g, col in st["groups"].items():
            ii = np.array([pos[n] for n in lay["groups"][g] if n in pos], dtype=int)
            ax.scatter(x[ii], y[ii], s=10 if len(ii) < 10 else 2.5, c=col, linewidths=0)
        fig.savefig(OUT / f"meeting-{name}.png", facecolor=st["bg"], bbox_inches="tight", pad_inches=0.05)
        plt.close(fig)

    META.parent.mkdir(parents=True, exist_ok=True)
    meta = {"manifest": Path(run["manifest"]).name, "seed": run["seed"], "dopamine_gain": gain,
            "f_cells_fore_hz": f_top, "yes": run["yes"], "song_onset_ms": run["song_onset_ms"],
            "placed_cells": len(lay["idx"]), "fired_placed": int(len(fired)), "fired_all": len(spikes)}
    META.write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(meta))


if __name__ == "__main__":
    main()
