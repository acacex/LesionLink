"""Local, read-only adapter for the frozen Validation run."""
from dataclasses import dataclass
from functools import wraps
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import numpy as np
from PIL import Image
import validation_runtime_loader as runtime_loader


class IntegrityError(Exception):
    pass


def guarded(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except IntegrityError:
            raise
        except Exception:
            pass
        raise IntegrityError("Validation integrity check failed.")
    return wrapper


def require(ok):
    if not ok:
        raise IntegrityError("Validation integrity check failed.")


@dataclass(repr=False)
class Manifest:
    _rows: dict
    _receipts: dict
    _saved: dict
    _cache: Path
    _runtime: object


@dataclass(frozen=True)
class DemoCase:
    label: str


@dataclass(frozen=True)
class GalleryItem:
    position: int


@dataclass(frozen=True)
class Match:
    rank: int
    image: Image.Image
    similarity: float


@dataclass(frozen=True)
class Top5Result:
    matches: tuple[Match, ...]
    verified: bool


@dataclass(frozen=True)
class GroundTruth:
    rank: int | None


def checked_bytes(path, expected):
    data = path.read_bytes()
    require(sha256(data).hexdigest() == expected)
    return data


@guarded
def load_manifest(root: Path) -> Manifest:
    runtime = runtime_loader.load(root)
    rows = list(runtime.rows.values())
    return Manifest({f"Case {n:02}": r for n, r in enumerate(rows, 1)}, runtime.receipts,
                    runtime.scores, runtime.root / "features", runtime)


def list_demo_cases(m: Manifest) -> list[DemoCase]:
    return [DemoCase(label) for label in m._rows]


def row(m, case_id):
    if case_id not in m._rows:
        raise IntegrityError("Choose an available Validation case.")
    return m._rows[case_id]


def image(m, name):
    data = runtime_loader.image_bytes(m._runtime, name)
    with Image.open(BytesIO(data)) as src:
        require(src.width * src.height <= Image.MAX_IMAGE_PIXELS)
        return Image.frombytes("RGB", src.size, src.convert("RGB").tobytes())


@guarded
def get_query_image(m: Manifest, case_id: str) -> Image.Image:
    return image(m, row(m, case_id)["query"])


def get_gallery(m: Manifest, case_id: str) -> list[GalleryItem]:
    return [GalleryItem(i) for i in range(len(row(m, case_id)["gallery"]))]


def score(query_emb: np.ndarray, gallery_embs: np.ndarray) -> np.ndarray:
    require(query_emb.shape == (384,) and gallery_embs.ndim == 2 and gallery_embs.shape[1] == 384)
    values = np.asarray([float(np.dot(query_emb, target)) for target in gallery_embs])
    require(np.isfinite(values).all())
    return values


def verify_scores(recomputed: np.ndarray, saved: np.ndarray) -> None:
    require(recomputed.ndim == 1 and recomputed.shape == saved.shape)
    require(np.isfinite(recomputed).all() and np.isfinite(saved).all())
    require(np.allclose(recomputed, saved, rtol=1e-5, atol=1e-6))


def ranked(m, r):
    def embedding(name):
        with np.load(m._runtime.feature_paths[name], allow_pickle=False) as source:
            require(source["sha256"].item() == m._receipts[name]["sha256"])
            vec = source["dinov2"]
            require(vec.dtype == np.float32 and vec.shape == (384,) and np.isclose(np.linalg.norm(vec), 1))
            return vec
    if len(r["gallery"]) < 5:
        raise IntegrityError("This case has fewer than five follow-up images. Choose another case.")
    scores = score(embedding(r["query"]), np.stack([embedding(i) for i in r["gallery"]]))
    verify_scores(scores, np.asarray(m._saved[r["query"]]["scores"]["dinov2"]))
    return scores, np.argsort(-scores, kind="stable")[:5]


@guarded
def top5(m: Manifest, case_id: str) -> Top5Result:
    r = row(m, case_id)
    scores, order = ranked(m, r)
    return Top5Result(tuple(Match(n, image(m, r["gallery"][i]), float(scores[i]))
                            for n, i in enumerate(order, 1)), True)


@guarded
def reveal_ground_truth(m: Manifest, case_id: str) -> GroundTruth:
    r = row(m, case_id)
    _, order = ranked(m, r)
    return GroundTruth(next((n for n, i in enumerate(order, 1) if r["gallery"][i] == r["positive"]), None))


def redact(payload: dict) -> dict:
    """Construct a fresh display record from approved scalar and RGB fields."""
    safe = {}
    for key, value in payload.items():
        if key == "rank" and type(value) is int and 1 <= value <= 5:
            safe[key] = value
        elif key == "similarity" and type(value) is float and np.isfinite(value):
            safe[key] = value
        elif key == "image" and isinstance(value, Image.Image) and value.mode == "RGB":
            safe[key] = Image.frombytes("RGB", value.size, value.tobytes())
    return safe
