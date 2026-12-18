"""Scores photos of a face for the dating page: a percentile among rated faces, and the tenth it falls in.

YuNet finds the face and the eyes; the face is cut out, levelled and put on grey; CLIP ViT-B/32 describes it as 512
numbers; a linear layer trained on human ratings (MEBeauty) turns those into a score. It predicts average opinion in
two datasets, not attractiveness. Check against human ratings: scripts/app/check_faces.py, results/app/face_reference.json.

Photos stay in memory: nothing here writes, logs or sends them.
"""
import json
from functools import cache
from threading import Lock

import cv2
import numpy as np
import onnxruntime as ort

from flytrap.core.config import DATA, ROOT

FOLDER = DATA / "faces"
REFERENCE = ROOT / "results" / "app" / "face_reference.json"
CLIP, YUNET = "clip_vision_q.onnx", "yunet.onnx"
WEIGHTS = {"women": "w-Ef.json", "men": "w-E.json"}
LAYER_OF = {"Female": "women", "Male": "men"}      # the rated faces' labels

DETECT_PX = 640                                    # longest side of the copy searched for faces
MIN_CONFIDENCE = 0.6
MIN_WIDTH_PX = 80
RIVAL_AREA = 0.25                                  # a second face half as wide: ask, the largest may be a print
SIZE = 224                                         # CLIP's input side
CLIP_MEAN, CLIP_STD = np.array([.48145466, .4578275, .40821073]), np.array([.26862954, .26130258, .27577711])
SKIN_MEAN, SKIN_STD = np.array([150, 118, 102]), np.array([48, 44, 42])   # phenotype's fixed colour and contrast
NEUTRAL_POSE = [0, 0, 0, 0, .38]                   # the layer's pose inputs: no smile, mouth shut, facing the camera

_detector_lock = Lock()                            # the detector keeps its input size between calls


class FaceError(Exception):
    """The photo can't be scored. `reason`: "unreadable", "none", "many" or "small"; `photo`: its place in the list."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason
        self.photo = 0


def ready() -> bool:
    return all((FOLDER / name).exists() for name in (CLIP, YUNET, *WEIGHTS.values()))


def score(photos: list[bytes], layer: str) -> dict:
    """One person's place among the rated faces of `layer` ("women" or "men"): the mean raw score of their photos, ranked.

    The same photo always gives the same score, but two photos of one person can differ by several steps.
    """
    _check_layer(layer)
    if not photos:
        raise ValueError("no photos")
    raws = []
    for i, data in enumerate(photos):
        try:
            raws.append(raw_score(_decode(data), layer))
        except FaceError as e:
            e.photo = i
            raise
    ref = reference()[layer]
    percentile = percentile_of(float(np.mean(raws)), ref)
    return {"percentile": percentile, "step": step_of(percentile), "n_ref": len(ref), "layer": layer}


def raw_score(img_rgb: np.ndarray, layer: str) -> float:
    _check_layer(layer)
    img_rgb, box, eyes = _find_face(img_rgb)
    face = _on_grey(crop(img_rgb, box, eyes), box)
    both = _describe(face) + _describe(face[:, ::-1])
    w = _weights(layer)
    return w["b0"] + float(np.dot(np.r_[both / np.linalg.norm(both), NEUTRAL_POSE], w["v"]))


def percentile_of(raw: float, ref: list[float]) -> int:
    """Whole percent of the sorted rated scores that lie below `raw`."""
    return int(100 * np.searchsorted(ref, raw) // len(ref))


def step_of(percentile: int) -> int:
    return min(10, percentile // 10 + 1)


def pick_face(boxes) -> int:
    """The index of the one face to score, from (x, y, width, height) boxes in photo pixels."""
    if len(boxes) == 0:
        raise FaceError("none")
    area = [w * h for _, _, w, h in boxes]
    order = np.argsort(area)[::-1]
    if len(order) > 1 and area[order[1]] >= RIVAL_AREA * area[order[0]]:
        raise FaceError("many")
    if boxes[order[0]][2] < MIN_WIDTH_PX:
        raise FaceError("small")
    return int(order[0])


def crop(img: np.ndarray, box, eyes) -> np.ndarray:
    """The face turned until its eyes are level, as a SIZE x SIZE square a little larger than the face."""
    x, y, w, h = box
    (ax, ay), (bx, by) = eyes
    angle = np.arctan2(by - ay, bx - ax)
    k = _scale(box)
    centre = np.array([x + w / 2, y + h / 2])
    if k < 1:                                      # average the detail away first; warping alone would alias
        small = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        centre = centre * [small.shape[1] / img.shape[1], small.shape[0] / img.shape[0]]
        img, zoom = small, 1.0
    else:
        zoom = k
    turn = zoom * np.array([[np.cos(angle), np.sin(angle)], [-np.sin(angle), np.cos(angle)]])
    middle = np.array([SIZE / 2, SIZE / 2 + .07 * h * k])          # leaves room for the forehead
    return cv2.warpAffine(img, np.c_[turn, middle - turn @ centre], (SIZE, SIZE),
                          flags=cv2.INTER_LINEAR if k < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def _scale(box) -> float:
    return SIZE / (1.45 * box[3])


def _on_grey(face: np.ndarray, box) -> np.ndarray:
    """An oval around the face in fixed colour and contrast on plain grey, so lighting and background count less."""
    mask = np.zeros((SIZE, SIZE), np.uint8)
    cv2.ellipse(mask, (SIZE // 2, SIZE // 2), (int(box[2] * _scale(box) * .58), int(SIZE * .46)), 0, 0, 360, 255, -1)
    mask = cv2.GaussianBlur(mask, (0, 0), 4)
    inside, face = mask > 200, face.astype(float)
    mean, std = face[inside].mean(0), face[inside].std(0) + 1e-9
    face = np.clip(SKIN_MEAN + (face - mean) / std * SKIN_STD, 0, 255)
    a = (mask / 255)[..., None]
    return face * a + 128 * (1 - a)


def _decode(data: bytes) -> np.ndarray:
    try:
        img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)      # also turns phone photos upright
    except cv2.error:
        img = None
    if img is None:
        raise FaceError("unreadable")
    return np.ascontiguousarray(img[..., ::-1])


def _find_face(img: np.ndarray):
    """The photo turned upright, the chosen face's box and its two eyes (the one on the photo's left first), in pixels.

    The detector also finds sideways faces, with the eyes misplaced, but is surest of upright ones.
    """
    turned = [np.ascontiguousarray(np.rot90(img, k)) for k in range(4)]
    found = [_detect(t) for t in turned]
    best = int(np.argmax([f[:, 14].max(initial=0) for f in found]))
    faces = found[best]
    face = faces[pick_face([f[:4] for f in faces])]
    return turned[best], face[:4], (face[4:6], face[6:8])


def _detect(img: np.ndarray) -> np.ndarray:
    """One row per face in photo pixels: box (4), five landmarks (10); then the detector's confidence."""
    k = min(1.0, DETECT_PX / max(img.shape[:2]))
    small = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else img
    with _detector_lock:
        detector = _detector()
        detector.setInputSize((small.shape[1], small.shape[0]))
        found = detector.detect(small[..., ::-1].copy())[1]
    if found is None:
        return np.empty((0, 15))
    return np.c_[found[:, :14] / k, found[:, 14]]


def _describe(face: np.ndarray) -> np.ndarray:
    pixels = ((face / 255 - CLIP_MEAN) / CLIP_STD).transpose(2, 0, 1)[None].astype(np.float32)
    v = _clip().run(["image_embeds"], {"pixel_values": pixels})[0][0].astype(float)
    return v / np.linalg.norm(v)


def _check_layer(layer: str) -> None:
    if layer not in WEIGHTS:
        raise ValueError(f"layer {layer!r}; use one of {sorted(WEIGHTS)}")


@cache
def reference() -> dict:
    """{"women": sorted raw scores of the rated faces, "men": ...}."""
    return json.loads(REFERENCE.read_text(encoding="utf-8"))["scores"]


@cache
def _weights(layer: str) -> dict:
    return json.loads((FOLDER / WEIGHTS[layer]).read_text(encoding="utf-8"))


@cache
def _detector():
    return cv2.FaceDetectorYN.create(str(FOLDER / YUNET), "", (DETECT_PX, DETECT_PX), MIN_CONFIDENCE)


@cache
def _clip() -> ort.InferenceSession:
    ort.disable_telemetry_events()
    return ort.InferenceSession(str(FOLDER / CLIP), providers=["CPUExecutionProvider"])
