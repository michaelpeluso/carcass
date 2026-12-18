"""Accuracy pass (2026-11-29): recompute every number the Mind page's text shows, straight from the result tables and
summary files, without the app's code (flytrap.app). `shown` is what the page rendered on 2026-11-29; the script
prints OK or MISMATCH per number. Record: results/app/accuracy_check.md. Run: .venv/Scripts/python scripts/app/accuracy_check.py"""
import json
from pathlib import Path
import pandas as pd

from flytrap.core import params

R = Path("results")
L = R / "c2" / "ladder_f1"
checks = json.loads((R / "c2/final/checks.json").read_text(encoding="utf-8"))
DA = "edge_gain:mal->p1=0.138"


def rate(folder, condition, profile, point=1, state=None):
    t = pd.read_parquet(L / folder / "results.parquet")
    t = t[(t.condition == condition) & (t.profile == profile) & (t.sweep_point == point)]
    if state == "da": t = t[t.model.str.contains(DA, regex=False)]
    if state == "wire": t = t[~t.model.str.contains(DA, regex=False)]
    c = t.yes.dropna()
    return int((c == 1).sum()), len(c)


def pct(k, n):
    v = k / n
    return f"{v*100:.{1 if v < 0.1 else 0}f}%"


out = []
def chk(label, shown, got):
    out.append((label, shown, got, "OK" if str(shown) == str(got) else "MISMATCH"))

# H0
for prof, shown in [("virgin_female", "46%"), ("mated_female", "13%"), ("male", "6.6%"), ("no_cue", "0.5%")]:
    k, n = rate("calibration_m2_cva_da_fa", "baseline", prof)
    chk(f"H0 dopamine {prof} ({k}/{n})", shown, pct(k, n))
cal = checks["discrimination_da"]["items"]
chk("H0 calibration items passing", "3/3", f"{sum(i.get('outcome')=='pass' for i in cal)}/{len(cal)}")
ho = checks["held_out"]["retest"]["tests"]
chk("H0 held-out passing", "0/3", f"{sum(i['passes'] is True for i in ho)}/{len(ho)}")

# H1
h1 = checks["reserved_f1"]["dopamine state"]["h1"]; f1 = h1["points"]["1"]
t = pd.read_parquet(L / "h1_combos_m2_cva_da_fa/results.parquet")
z0 = 0
for combo in h1["test"]:
    c = t[(t.profile == combo) & (t.sweep_point == 0)].yes.dropna()
    z0 += int((c == 1).sum() == 0)
chk("H1 held-out mixtures with no yes at low rate", 2, z0)
chk("H1 loglik gap", "0.004", f"{abs(f1['additive']['held_out_loglik'] - f1['veto']['held_out_loglik']):.3f}")
chk("H1 Gr32a weight", "-0.04", f"{f1['additive']['weights']['gr32a_grn']:.2f}")
chk("H1 Or67d weight", "0.04", f"{f1['additive']['weights']['or67d_orn']:.2f}")
chk("H1 veto require/veto", "f_cells_fore/m_cells_fore", f"{'+'.join(f1['veto']['require'])}/{'+'.join(f1['veto']['veto'])}")
w1 = checks["reserved_f1"]["wiring alone"]["h1"]["points"]["1"]
chk("H1 wiring additive loglik", "-0.18", f"{w1['additive']['held_out_loglik']:.2f}")
chk("H1 wiring veto loglik", "-0.17", f"{w1['veto']['held_out_loglik']:.2f}")
chk("H1 better rule (dopamine, point 1)", "additive", f1["better"])

# H2
F = "h2_lesions_m2_da_cva_f1"
for (cond, prof), shown in [(("baseline", "virgin_female"), "44%"), (("lesion:p1", "virgin_female"), "0.0%"),
                            (("lesion:mal", "virgin_female"), "87%"), (("baseline", "male"), "9.7%"),
                            (("lesion:mal", "male"), "9.7%"), (("lesion:p1", "male"), "8.7%"), (("baseline", "no_cue"), "1.0%")]:
    k, n = rate(F, cond, prof)
    chk(f"H2 {cond} {prof} ({k}/{n})", shown, pct(k, n))
k, n = rate("p1a_m2_cva_da_fa", "baseline", "p1a_activation")
chk(f"H2 P1 activation ({k}/{n})", "87%", pct(k, n))
wi = {i["id"]: i for i in checks["reserved_f1"]["wiring alone"]["items"]}
for iid, shown in [("RES-P1-LESION", "pass"), ("RES-MAL-LESION-FEMALE", "pass"), ("RES-MAL-LESION-MALE", "fail")]:
    p = wi[iid]["points"]["1"]["passes"]
    chk(f"H2 wiring {iid} point 1", shown, "pass" if p is True else "fail" if p is False else p)
di = {i["id"]: i for i in checks["reserved_f1"]["dopamine state"]["items"]}
chk("H2 RES-MAL-LESION-MALE (dopamine)", "fail", "pass" if di["RES-MAL-LESION-MALE"]["passes"] is True else "fail")

# H4
for prof, shown in [("virgin_female", "5.1%"), ("male", "7.1%")]:
    k, n = rate("calibration_m2_cva_fa", "baseline", prof)
    chk(f"H4 wiring {prof} ({k}/{n})", shown, pct(k, n))
item = wi["RES-DA-NO-INHIBITION"]
chk("H4 model ratio point 1", "11.0", f"{item['points']['1']['ratio']:.1f}")
chk("H4 item point 0", "fail", "pass" if item["points"]["0"]["passes"] is True else "fail")
chk("H4 item point 1", "pass", "pass" if item["points"]["1"]["passes"] is True else "fail")
chk("H4 item overall", "not passed", "passed" if item["passes"] is True else "not passed")
chk("H4 fly no-dopamine (ledger)", "4.4%", f"{params.get('readout.fallback_target_yes')*100:.1f}%")
chk("H4 fly ratio", "9.4", f"{params.get('dopamine.knockdown_yes')/params.get('readout.fallback_target_yes'):.1f}")
sw = json.loads((R / "c2/cva/h4_fit_h4_sweep_m2.json").read_text(encoding="utf-8"))
chk("H4 sweep model has no cva bypass", "True", str("cva_bypass" not in sw["model"]))

# H5
da = json.loads((R / "c2/decision_f1/decision_f1_da.json").read_text(encoding="utf-8"))
wd = json.loads((R / "c2/decision_f1/decision_f1_wiring.json").read_text(encoding="utf-8"))
s = da["dopamine"]["points"]["1"]["sdt"]; chk("H5 dopamine c / d", "unchanged/can't tell", f"{s['c']['verdict']}/{s['d']['verdict']}")
s = da["octopamine"]["points"]["1"]["sdt"]; chk("H5 octopamine c / d", "unchanged/unchanged", f"{s['c']['verdict']}/{s['d']['verdict']}")
s = wd["dopamine"]["points"]["1"]["sdt"]; chk("H5 wiring dopamine c / d change", "-0.87/+1.81", f"{s['c']['change']:+.2f}/{s['d']['change']:+.2f}".replace("+-", "-"))
chk("H5 RES-OA-MALE", "not passed", "passed" if di["RES-OA-MALE"]["passes"] is True else "not passed")
chk("H5 smallest change z (ledger)", "0.5", str(params.get("analysis.smallest_change_z")))
vt = json.loads((R / "vision/test.json").read_text(encoding="utf-8"))["dopamine state (scored)"]
chk("H5 TEST-VIS-GAIN", "fail", "pass" if vt["TEST-VIS-GAIN"] else "fail")
chk("H5 TEST-VIS-INIT change z point 1", "-0.9", f"{vt['TEST-VIS-INIT']['1']['change_z']:.1f}")
chk("H5 synthesis reading dopamine pt1", "no state moves any term", da["synthesis"]["1"]["reading"])
chk("H5 synthesis reading dopamine pt0", "can't tell", da["synthesis"]["0"]["reading"])
chk("H5 synthesis reading wiring pt1", "can't tell: only dopamine moves a term", wd["synthesis"]["1"]["reading"])

print("| check | number | shown | recomputed |")
print("|---|---|---|---|")
for a, b, c, d in out:
    print(f"| {d} | {a} | {b} | {c} |")
print(sum(d == "OK" for *_, d in out), "OK of", len(out))
