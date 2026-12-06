"""Answer-free public demo format. Read only fixed files inside the release."""
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import stat

import numpy as np
from PIL import Image

RELEASE = Path(__file__).resolve().parents[1]
BUNDLE = RELEASE / "public_demo"
MODEL = RELEASE / ".judge-model"
SCHEMA = "lesionlink-synthetic-textures-v1"
REVISION = "ed25f3a31f01632728cabb09d1542f84ab7b0056"
WEIGHTS = {
    "config.json": "1809f83e3bdb1609a501a610ad4a742f4fd8ae44d72ca4aa0df52d1f2ac8628d",
    "model.safetensors": "ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1",
    "preprocessor_config.json": "14e780d86fa1861f8751f868d7f45425b5feb55c38ca26f152ca5097ab30f828",
}


class IntegrityError(Exception):
    pass


def require(condition):
    if not condition:
        raise IntegrityError("Public demo files could not be verified.")


def plain(path, directory=False):
    info = path.lstat()
    require(not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    require(stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode))


def checked(path, digest, limit):
    plain(path)
    require(path.stat().st_size <= limit)
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == digest)
    return raw


def decode(raw):
    with Image.open(BytesIO(raw)) as im:
        require(im.format == "PNG" and im.size == (320, 320) and im.mode == "RGB")
        return Image.frombytes("RGB", im.size, im.tobytes())


@dataclass
class Runtime:
    images: dict
    queries: tuple
    gallery: tuple
    vectors: np.ndarray


def load(root, pin):
    if not root or Path(root) != BUNDLE:
        raise IntegrityError("Select the public_demo folder in this release.")
    if not re.fullmatch(r"[0-9a-fA-F]{64}", pin or ""):
        raise IntegrityError("The public demo fingerprint is missing or invalid.")
    try:
        plain(BUNDLE, directory=True)
        data = json.loads(checked(BUNDLE / "bundle.json", pin.lower(), 32768))
        require(set(data) == {"schema", "revision", "images", "gallery_sha256"})
        require(data["schema"] == SCHEMA and data["revision"] == REVISION)
        expected_ids = {f"query-{i:02}" for i in range(1, 4)} | {f"tile-{i:02}" for i in range(1, 10)}
        require(set(data["images"]) == expected_ids)
        images = {}
        for name, digest in data["images"].items():
            raw = checked(BUNDLE / (name + ".png"), digest, 2_000_000)
            decode(raw)
            images[name] = raw
        queries = tuple(sorted(n for n in images if n.startswith("query-")))
        gallery = tuple(sorted(n for n in images if n.startswith("tile-")))
        expected = {"bundle.json", "gallery.npy"} | {n + ".png" for n in images}
        require({p.name for p in BUNDLE.iterdir()} == expected)
        raw = checked(BUNDLE / "gallery.npy", data["gallery_sha256"], 200_000)
        vectors = np.load(BytesIO(raw), allow_pickle=False)
        require(vectors.shape == (len(gallery), 384) and vectors.dtype == np.float32)
        require(np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-5))
        vectors.setflags(write=False)
        return Runtime(images, queries, gallery, vectors)
    except Exception:
        raise IntegrityError("The public demo bundle is missing, damaged or unapproved.") from None


def encoder():
    """Use only the local upstream model, verified before Transformers sees it."""
    try:
        plain(MODEL, directory=True)
        require({p.name for p in MODEL.iterdir()} == set(WEIGHTS))
        for name, digest in WEIGHTS.items():
            checked(MODEL / name, digest, 100_000_000)
        import torch
        from transformers import AutoImageProcessor, AutoModel
        torch.set_num_threads(min(4, os.cpu_count() or 1))
        processor = AutoImageProcessor.from_pretrained(str(MODEL), use_fast=False, local_files_only=True, trust_remote_code=False)
        model = AutoModel.from_pretrained(str(MODEL), local_files_only=True, trust_remote_code=False, use_safetensors=True).eval()
        require(model.config.hidden_size == 384 and model.config.patch_size == 14)
    except Exception:
        raise IntegrityError("The verified offline DINOv2 encoder is unavailable.") from None

    def encode(image):
        with torch.inference_mode():
            inputs = processor(images=image, return_tensors="pt")
            cls = model(**inputs).last_hidden_state[0, 0]
            return torch.nn.functional.normalize(cls, dim=0).cpu().numpy()
    return encode
