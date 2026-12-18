"""The dating page's rules (become-the-female design, section 3a): every yes or no is one saved tap from the dating
grid, read at his current motivation and her current signals. Nothing here simulates; the grid is never altered.

- Each of his taps uses saved seed (his seed + taps) mod app.date_seeds, skipping seeds where he was already singing
  (Zhang 2018: the same chance per tap, for any tap and any gap between taps).
- A reply moves her scent by up to app.date_female_steps and his motivation by up to app.date_warmth_steps rungs, along
  the five dopamine settings of app.date_motivation_gains; mAL-silenced males have no rung to move.
- A no at the lowest rung ends the chat (tap-induced termination through mAL, Zhang 2018); he goes back to the crowd.
Scaffolds C18, C19. The memory of his mood is the app's, not the brain's."""
from dataclasses import dataclass, replace

import numpy as np

from flytrap.app import dating_grid
from flytrap.app.dating_grid import KINDS, SITUATIONS, Grid
from flytrap.app.saved import wilson
from flytrap.core import params

LADDER = KINDS[:5]                       # highest .. lowest motivation; mal_silenced is off the ladder
SCENTS = ("off", "low", "full")
METERS = {"push": "push", "brake": "brake", "arousal": "p1"}
HERS = {"none": ("off", False), "low_male": ("low", False), "full_male": ("full", False), "taken": ("low", True)}   # scent, taken
_LOADED: list[Grid] = []


def _grid() -> Grid:
    """The finished saved grid, loaded once."""
    if not _LOADED:
        _LOADED.append(dating_grid.load())
    return _LOADED[0]


@dataclass(frozen=True)
class Her:
    step: int                            # 1-10, her F-cell step (app.date_female_hz)
    scent: str = "off"                   # male scent on her: "off", "low" or "full"
    taken: bool = False                  # cVA plus low male scent (Laturney 2016)


@dataclass(frozen=True)
class Him:
    kind: str                            # who he started as (KINDS)
    seed: int                            # his first saved tap
    motivation: str                      # where he is now (KINDS; mal_silenced stays mal_silenced)
    taps: int = 0                        # saved seeds used so far
    matched: bool = False


@dataclass(frozen=True)
class Change:
    """What one reply did: her scent steps, male scent ("off" = none mentioned), taken, and warmth toward him."""
    female: int
    scent: str
    taken: bool
    warmth: int


def situation(her: Her) -> str:
    """Her grid situation: full male scent outranks taken (it lowers chance most); taken carries low male scent."""
    if her.scent not in SCENTS:
        raise ValueError(f"unknown scent {her.scent!r}; known: {SCENTS}")
    if her.scent == "full":
        return "full_male"
    if her.taken:
        return "taken"
    return "low_male" if her.scent == "low" else "none"


def _clamp(x: int, lo: int, hi: int) -> int:
    return max(lo, min(hi, x))


def apply(him: Him, her: Her, change: Change) -> tuple[Him, Her]:
    """One reply's change, each capped by the ledger. Her signals carry over: a reply that names no male scent or
    partner leaves them as they were."""
    if change.scent not in SCENTS:
        raise ValueError(f"unknown scent {change.scent!r}; known: {SCENTS}")
    most_f, most_w = params.get("app.date_female_steps"), params.get("app.date_warmth_steps")
    n_steps = len(params.get("app.date_female_hz"))
    step = _clamp(her.step + _clamp(change.female, -most_f, most_f), 1, n_steps)
    her = Her(step, her.scent if change.scent == "off" else change.scent, her.taken or change.taken)
    if him.motivation in LADDER:
        rung = LADDER.index(him.motivation) - _clamp(change.warmth, -most_w, most_w)
        him = replace(him, motivation=LADDER[_clamp(rung, 0, len(LADDER) - 1)])
    return him, her


def _cell(him: Him, her: Her) -> tuple[int, int, int]:
    return KINDS.index(him.motivation), SITUATIONS.index(situation(her)), her.step - 1


def tap(him: Him, her: Her) -> tuple[Him, bool]:
    """His next saved tap at the current cell. Seeds where he was already singing are skipped (and used up); a cell
    where every seed was already singing counts as a yes, since he is courting either way."""
    seeds = params.get("app.date_seeds")
    yes = _grid().yes[_cell(him, her)]
    for n in range(him.taps, him.taps + seeds):
        y = yes[(him.seed + n) % seeds]
        if not np.isnan(y):
            return replace(him, taps=n + 1), bool(y)
    return replace(him, taps=him.taps + seeds), True


def ends(him: Him, yes: bool) -> bool:
    """A no at the lowest rung ends the chat; warmth is applied first, and mAL-silenced males are off the ladder."""
    return not yes and him.motivation == LADDER[-1]


def next_round(males: list[Him], her: Her) -> list[tuple[Him, bool]]:
    """One more tap for every male not matched; a yes matches him."""
    out = []
    for him in males:
        if not him.matched:
            him, yes = tap(him, her)
            out.append((replace(him, matched=yes), yes))
    return out


def crowd(step: int, draw: int) -> list[Him]:
    """The 24 males (app.date_crowd per kind) on distinct seeds, shuffled by ``draw``, each after his first tap on
    her photo alone."""
    rng = np.random.default_rng(draw)
    kinds = [k for k, n in zip(KINDS, params.get("app.date_crowd")) for _ in range(n)]
    seeds = rng.choice(params.get("app.date_seeds"), size=len(kinds), replace=False)
    order = rng.permutation(len(kinds))
    out = []
    for i in order:
        him, yes = tap(Him(kinds[i], int(seeds[i]), kinds[i]), Her(step))
        out.append(replace(him, matched=yes))
    return out


def _chance(yes: np.ndarray) -> tuple[float, float, float]:
    """Share of decided taps that sang, with its 95% range; all already singing reads as certain."""
    decided = yes[~np.isnan(yes)]
    if not len(decided):
        return 1.0, 1.0, 1.0
    hits = int(decided.sum())
    return hits / len(decided), *wilson(hits, len(decided))


def why_not(him: Him, her: Her) -> dict:
    """Why he hasn't said yes: would app.date_warmth_steps warmer rungs ("mood") or app.date_female_steps more scent
    ("scent") lift his chance above the top of its current 95% range, and which lifts it more? Neither: "luck"."""
    grid = _grid()
    chance, _, hi = _chance(grid.yes[_cell(him, her)])
    warmer, _ = apply(him, her, Change(0, "off", False, params.get("app.date_warmth_steps")))
    _, scented = apply(him, her, Change(params.get("app.date_female_steps"), "off", False, 0))
    mood = _chance(grid.yes[_cell(warmer, her)])[0]
    scent = _chance(grid.yes[_cell(him, scented)])[0]
    reason = "luck" if max(mood, scent) <= hi else "mood" if mood > scent else "scent"
    return {"reason": reason, "chance": chance, "chance_if": {"mood": mood, "scent": scent}}


def _scaled(value: float, cells: np.ndarray) -> int:
    lo, hi = float(np.nanmin(cells)), float(np.nanmax(cells))
    return 50 if hi == lo else int(round(100 * (value - lo) / (hi - lo)))


def meters(him: Him, her: Her) -> dict:
    """Means over the 128 saved taps at his current cell, each also scaled so the grid's lowest and highest cell means
    are 0 and 100; ``singing`` is whether his song neurons fired on his last tap."""
    grid, cell = _grid(), _cell(him, her)
    out = {}
    for name, field in METERS.items():
        a = getattr(grid, field)
        value = float(a[cell].mean())
        out[name] = {"value": value, "scaled": _scaled(value, a.mean(axis=-1))}
    chances = np.array([[[_chance(c)[0] for c in s] for s in k] for k in grid.yes])
    chance, lo, hi = _chance(grid.yes[cell])
    out["chance"] = {"value": chance, "scaled": _scaled(chance, chances)}
    out["chance_range"] = [lo, hi]
    last = (him.seed + him.taps - 1) % params.get("app.date_seeds")
    out["singing"] = bool(him.taps and grid.song[cell][last] > 0)
    return out


_SORTED: dict[tuple[int, str], np.ndarray] = {}


def _rank(grid: Grid, field: str, value: float) -> int:
    """Where one tap's value falls among every saved tap of the grid, 0-100 (ties count half)."""
    key = (id(grid), field)
    if key not in _SORTED:
        a = getattr(grid, field).ravel()
        _SORTED[key] = np.sort(a[~np.isnan(a)])
    a = _SORTED[key]
    below, upto = np.searchsorted(a, value, "left"), np.searchsorted(a, value, "right")
    return int(round(100 * (below + upto) / 2 / len(a)))


def this_tap(him: Him, her: Her) -> dict:
    """His brain on the tap he just made (saved seed (seed + taps - 1) mod app.date_seeds at his current cell): P1
    spikes, the push and brake reaching P1, and song-neuron spikes, each with its rank among every saved tap; ``sang``
    is whether his song neurons fired. The chat writer reads these, so his line follows this tap, not the cell mean."""
    if him.taps < 1:
        raise ValueError("he has not tapped yet")
    grid, cell = _grid(), _cell(him, her)
    seed = (him.seed + him.taps - 1) % params.get("app.date_seeds")
    out = {}
    for name in ("p1", "push", "brake", "song"):
        value = float(getattr(grid, name)[cell][seed])
        out[name] = {"value": value, "rank": _rank(grid, name, value)}
    out["sang"] = bool(grid.song[cell][seed] > 0)
    return out


def table() -> dict[str, dict]:
    """Every cell of the saved grid as the page draws it (design B: heatmap, crowd chart, list icons, meters), keyed
    ``kind|situation|step``: the meters as ``meters`` gives them, without ``singing`` (that is one male's last tap),
    and ``why_not`` as for a male at that cell. The page reads every rate from here and computes none."""
    grid = _grid()
    means = {name: getattr(grid, field).mean(axis=-1) for name, field in METERS.items()}
    chances = np.array([[[_chance(c)[0] for c in s] for s in k] for k in grid.yes])
    out = {}
    for kind in KINDS:
        for sit, (scent, taken) in HERS.items():
            for step in range(1, grid.yes.shape[2] + 1):
                him, her = Him(kind, 0, kind), Her(step, scent, taken)
                cell = _cell(him, her)
                row = {name: {"value": float(means[name][cell]), "scaled": _scaled(float(means[name][cell]), means[name])}
                       for name in METERS}
                chance, lo, hi = _chance(grid.yes[cell])
                row["chance"] = {"value": chance, "scaled": _scaled(chance, chances)}
                row["chance_range"] = [lo, hi]
                row["why_not"] = why_not(him, her)
                out[f"{kind}|{sit}|{step}"] = row
    return out


def motivation_scaled(kind: str) -> int:
    """His motivation as 0-100 along the ladder; mAL-silenced males carry the typical male's dopamine setting."""
    if kind not in KINDS:
        raise ValueError(f"unknown kind {kind!r}; known: {KINDS}")
    rung = LADDER.index("typical" if kind == "mal_silenced" else kind)
    return round(100 * (1 - rung / (len(LADDER) - 1)))
