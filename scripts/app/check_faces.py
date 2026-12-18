"""Checks the dating page's photo scorer (flytrap.app.faces); gates G1 and G2 of the dating page.

`reference` fetches 400 photos with human ratings from the SCUT-FBP5500 test split (Hugging Face copy
MnLgt/scut-fbp5500) into data/faces/scut/ and scores them. It prints how well the scores follow the ratings and how
often a photo tilted 15 degrees lands within one step of the original, and saves the sorted scores: numbers only, no
photos. `photos` scores your own pictures, one folder per person, and prints each photo's step and the step of their
average. A person passes when the photos lie within two steps, and is incomplete with fewer than three usable photos.

    .venv/Scripts/python scripts/app/check_faces.py reference             # -> results/app/face_reference.json
    .venv/Scripts/python scripts/app/check_faces.py photos <folder> women # <folder>/<person>/<photo>; or men
"""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
import requests
from scipy.stats import pearsonr

from flytrap.app import faces

SCUT = faces.FOLDER / "scut"
ROWS = ("https://datasets-server.huggingface.co/rows?dataset=MnLgt/scut-fbp5500&config=default&split=test"
        "&offset={}&length=100")
OFFSETS = (0, 250, 500, 750)                         # 4 x 100 rows, the faces of the first test
NEEDED = {"women": 0.75, "men": 0.55}                # G1: correlation with the human ratings
TILT, TILT_SHARE = 15, 0.84                          # G1: degrees, share within one step
G2_SPREAD, G2_PHOTOS = 2, 3                          # G2: one person's photos, most steps apart; photos needed


def fetch_rated_faces() -> list[dict]:
    meta = SCUT / "meta.json"
    if meta.exists():
        return json.loads(meta.read_text())
    SCUT.mkdir(parents=True, exist_ok=True)

    def get(url):
        reply = requests.get(url, timeout=60)
        reply.raise_for_status()
        return reply

    def save(row):
        (SCUT / f"{row['row_idx']}.jpg").write_bytes(get(row["row"]["image"]["src"]).content)
        return {"id": row["row_idx"], **{k: row["row"][k] for k in ("beauty_score", "race", "gender")}}

    rows = [r for offset in OFFSETS for r in get(ROWS.format(offset)).json()["rows"]]
    with ThreadPoolExecutor(8) as pool:
        rated = list(pool.map(save, rows))
    meta.write_text(json.dumps(rated))               # last, so an interrupted download starts over
    return rated


def tilted(img: np.ndarray) -> np.ndarray:
    h, w = img.shape[:2]
    return cv2.warpAffine(img, cv2.getRotationMatrix2D((w / 2, h / 2), TILT, 1), (w, h), borderMode=cv2.BORDER_REPLICATE)


def try_score(img: np.ndarray, layer: str) -> float:
    try:
        return faces.raw_score(img, layer)
    except faces.FaceError:
        return np.nan


def reference() -> None:
    rated = fetch_rated_faces()
    scores, report, passed = {}, {}, True
    for layer in faces.WEIGHTS:
        group = [m for m in rated if faces.LAYER_OF[m["gender"]] == layer]
        imgs = [np.ascontiguousarray(cv2.imread(str(SCUT / f"{m['id']}.jpg"))[..., ::-1]) for m in group]
        raw, tilt = (np.array([try_score(f(im), layer) for im in imgs]) for f in (lambda im: im, tilted))
        ok = ~np.isnan(raw)
        ref = np.sort(raw[ok]).tolist()
        r = pearsonr(raw[ok], np.array([m["beauty_score"] for m in group])[ok])
        ci = r.confidence_interval()
        both = ok & ~np.isnan(tilt)
        step = lambda s: faces.step_of(faces.percentile_of(s, ref))  # noqa: E731
        # a tilted copy that is refused counts as a miss
        share = sum(abs(step(a) - step(b)) <= 1 for a, b in zip(raw[both], tilt[both])) / ok.sum()
        good = r.statistic >= NEEDED[layer] and share >= TILT_SHARE
        passed &= good
        scores[layer] = [round(s, 4) for s in ref]
        report[layer] = {"n": int(ok.sum()), "refused": int((~ok).sum()), "r_human": round(float(r.statistic), 3),
                         "r_human_ci95": [round(float(ci.low), 3), round(float(ci.high), 3)], "tilt_within_one_step": round(float(share), 3)}
        print(f"{layer}: {report[layer]}  needs r >= {NEEDED[layer]}, tilt >= {TILT_SHARE}: {'pass' if good else 'FAIL'}")
    print("G1", "passes" if passed else "FAILS")
    out = {"what": "Sorted raw scores of flytrap.app.faces on rated photos; a new photo's percentile is its place here",
           "source": "400 photos of the SCUT-FBP5500 test split (Liang et al. 2018), Hugging Face MnLgt/scut-fbp5500, "
                     f"rows {', '.join(f'{o}-{o + 99}' for o in OFFSETS)}; Asian and Caucasian faces only",
           "licence": "SCUT-FBP5500: non-commercial research use. Rating layers: CC BY-NC 4.0, fitted on MEBeauty",
           "check": report, "scores": scores}
    faces.REFERENCE.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")


def photos(folder: Path, layer: str) -> None:
    for person in sorted(p for p in folder.iterdir() if p.is_dir()):
        steps, usable, notes = [], [], []
        for photo in sorted(p for p in person.iterdir() if p.is_file()):
            try:
                data = photo.read_bytes()
                steps.append(faces.score([data], layer)["step"])
                usable.append(data)
            except faces.FaceError as e:
                notes.append(f"{photo.name}: {e.reason}")
        if len(steps) < G2_PHOTOS:
            verdict = "incomplete"
        else:
            verdict = "pass" if max(steps) - min(steps) <= G2_SPREAD else "FAIL"
        average = faces.score(usable, layer)["step"] if usable else None
        print(f"{person.name}: steps {steps}, average {average}: {verdict}", *notes, sep="  ")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="mode", required=True)
    sub.add_parser("reference")
    p = sub.add_parser("photos")
    p.add_argument("folder", type=Path)
    p.add_argument("layer", choices=sorted(faces.WEIGHTS))
    args = parser.parse_args()
    reference() if args.mode == "reference" else photos(args.folder, args.layer)


if __name__ == "__main__":
    main()
