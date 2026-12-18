"""flytrap.app.faces: the photo scorer. The model files are only needed by the tests marked `needs_models`."""
import json

import cv2
import numpy as np
import pytest

from flytrap.app import faces

needs_models = pytest.mark.skipif(not faces.ready(), reason="run scripts/app/fetch_face_models.py")
SCUT = faces.FOLDER / "scut"
needs_scut = pytest.mark.skipif(not (faces.ready() and (SCUT / "meta.json").exists()),
                                reason="run scripts/app/check_faces.py reference")


def jpeg(img_rgb) -> bytes:
    return cv2.imencode(".jpg", img_rgb[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 95])[1].tobytes()


def rated_face(n: int = 0):
    meta = json.loads((SCUT / "meta.json").read_text())[n]
    return cv2.imread(str(SCUT / f"{meta['id']}.jpg"))[..., ::-1], faces.LAYER_OF[meta["gender"]]


# a photo the scorer cannot use
@pytest.mark.parametrize("data", [b"\x00\x00\x00\x18ftypheic", b"", b"not a photo"])
def test_not_an_image(data):
    with pytest.raises(faces.FaceError) as e:
        faces.score([data], "women")
    assert e.value.reason == "unreadable"


@pytest.mark.parametrize("boxes,reason", [([], "none"), ([(0, 0, 300, 300), (400, 0, 260, 260)], "many"),
                                          ([(0, 0, 60, 70)], "small")])
def test_gate(boxes, reason):
    with pytest.raises(faces.FaceError) as e:
        faces.pick_face(boxes)
    assert e.value.reason == reason


def test_a_second_face_half_as_wide_is_refused():
    """The largest face can be a print on a T-shirt, so a clear second one means asking for another photo."""
    with pytest.raises(faces.FaceError) as e:
        faces.pick_face([(0, 0, 300, 380), (400, 0, 210, 265)])
    assert e.value.reason == "many"


def test_small_bystander_is_ignored():
    assert faces.pick_face([(0, 0, 300, 300), (400, 0, 90, 90)]) == 0


def test_largest_face_wins_whatever_the_order():
    assert faces.pick_face([(400, 0, 90, 90), (0, 0, 300, 300)]) == 1


def test_unknown_layer():
    with pytest.raises(ValueError):
        faces.score([b""], "robots")


def test_no_photos():
    with pytest.raises(ValueError):
        faces.score([], "women")


# the score
def test_step_is_a_tenth():
    assert [faces.step_of(p) for p in (0, 9, 10, 72, 100)] == [1, 1, 2, 8, 10]


def test_percentile_is_the_share_of_rated_faces_below():
    ref = [1.0, 2.0, 3.0, 4.0]
    assert [faces.percentile_of(s, ref) for s in (0.5, 1.0, 2.5, 9.0)] == [0, 0, 50, 100]


def fake_photos(monkeypatch, raws: dict):
    """Photos named by their bytes, each with a fixed raw score; None means no face."""
    def raw(img, layer):
        if raws[img] is None:
            raise faces.FaceError("none")
        return raws[img]
    monkeypatch.setattr(faces, "_decode", lambda data: data)
    monkeypatch.setattr(faces, "raw_score", raw)
    monkeypatch.setattr(faces, "reference", lambda: {"women": [float(n) for n in range(100)]})


def test_photos_are_averaged_before_ranking(monkeypatch):
    fake_photos(monkeypatch, {b"a": 10.5, b"b": 20.5, b"c": 80.5})
    out = faces.score([b"a", b"b", b"c"], "women")
    assert out == {"percentile": 38, "step": 4, "n_ref": 100, "layer": "women"}     # mean 37.17; the middle gives 21


def test_error_names_the_photo(monkeypatch):
    fake_photos(monkeypatch, {b"a": 10.5, b"b": None})
    with pytest.raises(faces.FaceError) as e:
        faces.score([b"a", b"b"], "women")
    assert (e.value.reason, e.value.photo) == ("none", 1)


# the crop
def test_crop_levels_the_eyes():
    img = np.full((600, 600, 3), 90, np.uint8)
    eyes = ((240, 330), (340, 270))                      # head tilted: the right-hand eye sits 60 px higher
    cv2.circle(img, eyes[0], 12, (255, 0, 0), -1)
    cv2.circle(img, eyes[1], 12, (0, 255, 0), -1)
    out = faces.crop(img, (180, 180, 240, 300), eyes).astype(int)
    row = [np.argwhere(out[..., c] - out[..., 2] > 80).mean(0)[0] for c in (0, 1)]
    assert abs(row[0] - row[1]) < 1.5


def test_crop_of_a_huge_photo_is_smooth():
    """Fine detail must average out when a 12-megapixel face shrinks to 224 px, not turn into speckle."""
    img = np.zeros((3000, 3000, 3), np.uint8)
    img[::2, 1::2] = img[1::2, ::2] = 255
    out = faces.crop(img, (900, 700, 1200, 1500), ((1200, 1300), (1800, 1300)))
    assert out[60:160, 60:160].std() < 10


# with the model files
@needs_models
def test_photo_without_a_face():
    with pytest.raises(faces.FaceError) as e:
        faces.score([jpeg(np.full((400, 400, 3), 128, np.uint8))], "women")
    assert e.value.reason == "none"


@needs_scut
def test_group_photo_is_refused():
    img, layer = rated_face()
    with pytest.raises(faces.FaceError) as e:
        faces.score([jpeg(np.hstack([img, img]))], layer)
    assert e.value.reason == "many"


@needs_scut
def test_score_of_a_rated_face():
    img, layer = rated_face()
    out = faces.score([jpeg(img)], layer)
    assert set(out) == {"percentile", "step", "n_ref", "layer"} and out["layer"] == layer
    assert out["step"] == faces.step_of(out["percentile"]) and out["n_ref"] == {"women": 205, "men": 195}[layer]


@needs_scut
def test_sideways_phone_photo_is_turned_upright():
    """Phones store the photo unrotated and say which way is up in EXIF tag 274; 6 means turn 90 degrees clockwise."""
    from io import BytesIO
    from PIL import Image
    img, layer = rated_face()
    stored, buf = Image.fromarray(np.ascontiguousarray(np.rot90(img))), BytesIO()
    exif = Image.Exif()
    exif[274] = 6
    stored.save(buf, "jpeg", quality=95, exif=exif)
    assert abs(faces.score([buf.getvalue()], layer)["step"] - faces.score([jpeg(img)], layer)["step"]) <= 1


@needs_scut
@pytest.mark.parametrize("turns", [1, 2, 3])
def test_turned_photo_without_a_tag_is_scored_upright(turns):
    """Chat apps and screenshots drop the EXIF tag, so the photo itself has to show which way is up."""
    img, layer = rated_face()
    turned = np.ascontiguousarray(np.rot90(img, turns))
    assert faces.raw_score(turned, layer) == pytest.approx(faces.raw_score(img, layer), abs=1e-6)
