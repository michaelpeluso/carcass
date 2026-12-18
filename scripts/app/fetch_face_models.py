"""Downloads the four files the dating page's photo scorer needs (about 89 MB) into data/faces/, once.

Each file is pinned by SHA-256; one that is already correct is skipped, and a wrong download is not kept. Licences:
CLIP ViT-B/32 (OpenAI) and YuNet (OpenCV Zoo) are MIT. The two rating layers are from delriodevelops/phenotype under
CC BY-NC 4.0, fitted on the MEBeauty database (github.com/fbplab/MEBeauty-database): non-commercial use only.

    .venv/Scripts/python scripts/app/fetch_face_models.py
"""
import hashlib

import requests

from flytrap.app import faces

PHENOTYPE = ("https://raw.githubusercontent.com/delriodevelops/phenotype/"
             "7bd7302b653060dd99b64665d386715249e7d2f3/public/models/")
FILES = {
    faces.CLIP: ("https://huggingface.co/Xenova/clip-vit-base-patch32/resolve/"
                 "6b7c523703ae26e39be4b03774966f8571c7f523/onnx/vision_model_quantized.onnx",
                 "583fd1110a514667812fee7d684952aaf82a99b959760c8d7dca7e0ab9839299"),
    faces.YUNET: ("https://github.com/opencv/opencv_zoo/raw/eb9f4f2d4b79b58e5513b5d25d5f0243a8357bf4/"
                  "models/face_detection_yunet/face_detection_yunet_2023mar.onnx",
                  "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4"),
    faces.WEIGHTS["men"]: (PHENOTYPE + "w-E.json", "2a71e61c2921e45e10aebc987dcc00e3eae3e2c01892b0ed0de25dcd8362646f"),
    faces.WEIGHTS["women"]: (PHENOTYPE + "w-Ef.json",
                             "d3f209e4ee73110b1158b7f6485a14a136119f1d9c856360eb9a7e11d786d688"),
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    faces.FOLDER.mkdir(parents=True, exist_ok=True)
    for name, (url, digest) in FILES.items():
        path = faces.FOLDER / name
        if path.exists() and sha256(path.read_bytes()) == digest:
            print(f"{name}: already here")
            continue
        reply = requests.get(url, timeout=300)
        reply.raise_for_status()
        if sha256(reply.content) != digest:
            raise SystemExit(f"{name}: the download's checksum is {sha256(reply.content)}, not the pinned {digest}")
        path.write_bytes(reply.content)
        print(f"{name}: {len(reply.content) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
