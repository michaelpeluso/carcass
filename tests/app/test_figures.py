"""The app's drawn figures (scripts/app): one Home style whose colours match the app's theme, and every PNG drawn on
its page's background."""
import importlib.util
import re
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "app" / "public"
STUDY = ("f_cells_fore", "m_cells_fore", "gr32a_grn", "or67d_orn", "vab3", "mal", "p1", "song_dn")


def _script(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / "app" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def figstyle():
    return _script("figstyle")


def _theme_groups() -> dict:
    """THEMES[style].groups for the study groups, read from app/src/theme.ts."""
    ts = (ROOT / "app" / "src" / "theme.ts").read_text(encoding="utf-8")
    hues = {name: dict(re.findall(r"(\w+): '(#[0-9a-f]{6})'", re.search(rf"const {name} = \{{(.*?)\}}", ts, re.S)[1]))
            for name in ("LIGHT", "DARK")}
    body = re.search(r"groups: \{(.*?)\}", ts, re.S)[1]
    role = dict(re.findall(r"(\w+): (h\.\w+|ink|grey)", body))
    inks = dict(re.findall(r"\.\.\.scientific\((LIGHT|DARK), '(#[0-9a-f]{6})'", ts))
    out = {}
    for style, pal in (("journal", "LIGHT"), ("instrument", "DARK")):
        out[style] = {g: inks[pal] if role[g] == "ink" else hues[pal][role[g][2:]] for g in STUDY}
    return out


def _css_tokens(style: str) -> dict:
    css = (ROOT / "app" / "src" / "theme.css").read_text(encoding="utf-8")
    block = re.search(rf"html\[data-theme='{style}'\] \{{(.*?)\}}", css, re.S)[1]
    return dict(re.findall(r"--([\w-]+): (#[0-9a-f]{6});", block))


def test_group_colours_match_theme(figstyle):
    theme = _theme_groups()
    for style in ("journal", "instrument"):
        assert {g: figstyle.STYLES[style]["groups"][g] for g in STUDY} == theme[style]


def test_page_colours_match_css(figstyle):
    for style in ("journal", "instrument"):
        css = _css_tokens(style)
        s = figstyle.STYLES[style]
        assert (s["bg"], s["ink"], s["muted"], s["line"], s["accent"]) == \
            (css["bg"], css["text"], css["muted"], css["line"], css["accent"])


def _on_background(path: Path, bg: str) -> bool:
    from matplotlib import image
    px = image.imread(path)[0, 0, :3]
    want = np.array([int(bg[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    return bool(np.abs(px - want).max() <= 1 / 255 + 1e-6)


STAGE_PNGS = [(f"circuit/stage-{n}-{s}.png", s) for n in (1, 2, 3, 4) for s in ("journal", "instrument")] + \
    [(f"home/stages-{s}.png", s) for s in ("journal", "instrument")]


@pytest.mark.parametrize("rel,style", STAGE_PNGS)
def test_stage_images_exist_on_their_background(figstyle, rel, style):
    path = PUBLIC / rel
    assert path.exists(), f"run scripts/app/make_stage_images.py ({rel} missing)"
    assert _on_background(path, figstyle.STYLES[style]["bg"])


# Home figures (make_home_figures.py)

@pytest.fixture(scope="module")
def home():
    return _script("make_home_figures")


def test_lif_trace_rests_without_input(home):
    from flytrap.core import params
    t, v, spikes = home.lif_trace([], 1, 200)
    assert spikes == [] and np.allclose(v, params.get("lif.v_rest"), atol=1e-9) and t[-1] <= 200


def test_lif_trace_spikes_resets_and_refracts(home):
    from flytrap.core import params
    t, v, spikes = home.lif_trace([10.0], 1000, 60)
    assert spikes, "a 1000-synapse input must make the neuron fire"
    held = (t > spikes[0]) & (t < spikes[0] + params.get("lif.t_refractory") - 0.1)
    assert held.any() and np.allclose(v[held], params.get("lif.v_reset"))


def test_lif_trace_drops_input_while_refractory(home):
    """As the engine (Brian2 'unless refractory'): v and x are held, and an input arriving then is lost."""
    from flytrap.core import params
    _, v_one, spikes = home.lif_trace([10.0], 1000, 60)
    during = spikes[0] + params.get("lif.t_refractory") / 2
    _, v_two, _ = home.lif_trace([10.0, during], 1000, 60)
    assert np.allclose(v_one, v_two)


def test_neuron_illustration_crosses_only_in_second_burst(home):
    _, _, spikes = home.lif_trace(home.NEURON_INPUTS, home.NEURON_SYN_PER_INPUT, home.NEURON_T_END)
    assert spikes and min(spikes) > 140 and any(150 <= s <= home.NEURON_T_END for s in spikes)


def test_results_cells_reads_saved_payload(home):
    from flytrap.app.mind import mind_payload
    from flytrap.app.saved import saved_rates
    try:
        payload = mind_payload(saved_rates())
    except FileNotFoundError:
        pytest.skip("saved results not present")
    cells = home.results_cells(payload)
    assert 0.40 < cells["h0"][("virgin_female", "dopamine")][0] < 0.52
    assert 0.38 < cells["h2"][("baseline", "virgin_female")][0] < 0.50
    assert cells["h2"][("lesion:mal", "virgin_female")][0] > 0.8
    with pytest.raises(KeyError, match="h0"):
        home.results_cells({"h0": {"cells": []}, "h2": {"cells": []}})


def test_first_yes_seed_stops(home):
    calls = []

    def never(seed):
        calls.append(seed)
        return {"yes": 0.0}

    with pytest.raises(RuntimeError):
        home.first_yes_seed(never)
    assert calls == list(range(50))
    seed, run = home.first_yes_seed(lambda s: {"yes": 1.0 if s == 3 else 0.0, "seed": s})
    assert seed == 3 and run["seed"] == 3


HOME_PNGS = [(f"home/{n}-{s}.png", s) for n in ("encounter", "neuron", "levels", "results")
             for s in ("journal", "instrument")]


@pytest.mark.parametrize("rel,style", HOME_PNGS)
def test_home_figures_exist_on_their_background(figstyle, rel, style):
    path = PUBLIC / rel
    assert path.exists(), f"run scripts/app/make_home_figures.py ({rel} missing)"
    assert _on_background(path, figstyle.STYLES[style]["bg"])


def test_encounter_without_server_exits_and_keeps_images(home, monkeypatch, capsys):
    monkeypatch.setattr(home, "API", "http://127.0.0.1:9/api/")
    before = {p: p.stat().st_mtime for p in (PUBLIC / "home").glob("encounter-*.png")}
    meta = {}
    with pytest.raises(SystemExit) as stop:
        home.draw_encounter(meta)
    assert stop.value.code == 1 and "start the app server" in capsys.readouterr().err
    assert meta == {} and before == {p: p.stat().st_mtime for p in (PUBLIC / "home").glob("encounter-*.png")}


def test_home_figures_manifest_holds_no_local_paths():
    import json
    meta = json.loads((ROOT / "results" / "app" / "home_figures.json").read_text(encoding="utf-8"))
    text = json.dumps(meta)
    assert ":\\\\" not in text and "/Users/" not in text and "\\Users" not in text, "store run names, not local paths"
