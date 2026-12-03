"""Fail-closed reader for a dedicated Validation-only runtime bundle.

Bundle files are explicitly enumerated in bundle.json. No project scripts,
directory walks, network access, or Test artifacts are used here.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import re
from typing import Any

import numpy as np
from PIL import Image


SCHEMA = "lesionlink-validation-bundle-v1"
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
HEX_RE = re.compile(r"^[0-9a-f]{64}$")
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp"}
TOP_LEVEL = {"bundle.json", "validation_manifest.jsonl", "validation_receipts.jsonl", "validation_scores.jsonl", "images", "features"}


class RuntimeErrorSafe(Exception):
    """Safe error text; never includes a runtime path or image identifier."""


@dataclass(frozen=True)
class Runtime:
    root: Path
    rows: dict[str, dict[str, Any]]
    receipts: dict[str, dict[str, Any]]
    scores: dict[str, dict[str, Any]]
    images: dict[str, Path]
    feature_paths: dict[str, Path]


def _fail(condition: bool) -> None:
    if not condition:
        raise RuntimeErrorSafe("Approved Validation runtime is missing or invalid.")


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _inside(root: Path, relative: str) -> Path:
    p = Path(relative)
    _fail(not p.is_absolute() and all(part not in {"..", ""} for part in p.parts))
    current = root
    for part in p.parts:
        current = current / part
        _fail(not current.is_symlink())
        try:
            # Windows junctions and other reparse points expose this flag.
            _fail(not (current.stat().st_file_attributes & 0x40000000))
        except AttributeError:
            pass
    target = current.resolve(strict=True)
    _fail(target == root or root in target.parents)
    return target


def _read(root: Path, rel: str, expected: str) -> bytes:
    _fail(bool(HEX_RE.fullmatch(expected)))
    path = _inside(root, rel)
    _fail(path.is_file() and _digest(path.read_bytes()) == expected)
    return path.read_bytes()


def _jsonl(raw: bytes) -> list[dict[str, Any]]:
    try:
        return [json.loads(line) for line in raw.splitlines() if line.strip()]
    except Exception as exc:
        raise RuntimeErrorSafe("Approved Validation runtime is missing or invalid.") from None


def _unique_records(records: list[dict[str, Any]], key: str) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for item in records:
        value = item.get(key)
        _fail(isinstance(value, str) and bool(ID_RE.fullmatch(value)) and value not in out)
        out[value] = item
    return out


def _allowed_tree(root: Path, expected_files: set[Path]) -> None:
    # Explicitly inspect only the two approved asset directories, never recurse.
    expected_dirs = {root / "images", root / "features"}
    _fail({p for p in root.iterdir()} == {root / name for name in TOP_LEVEL})
    for directory in expected_dirs:
        _fail(directory.is_dir() and not directory.is_symlink())
        direct = set(directory.iterdir())
        wanted = {p for p in expected_files if p.parent == directory}
        _fail(direct == wanted and all(p.is_file() and not p.is_symlink() for p in direct))


def load(root: Path) -> Runtime:
    """Load a dedicated bundle; accepts only the documented file contract."""
    try:
        root = root.resolve(strict=True)
        _fail(root.is_dir() and not root.is_symlink())
        expected_descriptor = os.environ.get("LESIONLINK_RUNTIME_DESCRIPTOR_SHA256", "")
        _fail(bool(HEX_RE.fullmatch(expected_descriptor)))
        descriptor_bytes = (root / "bundle.json").read_bytes()
        _fail(_digest(descriptor_bytes) == expected_descriptor)
        descriptor = json.loads(descriptor_bytes)
        _fail(set(descriptor) == {"schema", "manifest", "receipts", "scores", "feature_dim"})
        _fail(descriptor["schema"] == SCHEMA and descriptor["feature_dim"] == 384)
        for key in ("manifest", "receipts", "scores"):
            entry = descriptor[key]
            _fail(isinstance(entry, dict) and set(entry) == {"path", "sha256"})
            _fail(entry["path"] == {"manifest":"validation_manifest.jsonl", "receipts":"validation_receipts.jsonl", "scores":"validation_scores.jsonl"}[key])
        manifest_records = _jsonl(_read(root, descriptor["manifest"]["path"], descriptor["manifest"]["sha256"]))
        receipt_records = _jsonl(_read(root, descriptor["receipts"]["path"], descriptor["receipts"]["sha256"]))
        score_records = _jsonl(_read(root, descriptor["scores"]["path"], descriptor["scores"]["sha256"]))
        rows = _unique_records(manifest_records, "query")
        receipts = _unique_records(receipt_records, "image")
        scores = _unique_records(score_records, "query")
        _fail(bool(rows) and rows.keys() == scores.keys())
        image_paths: dict[str, Path] = {}
        feature_paths: dict[str, Path] = {}
        expected_files: set[Path] = set()
        all_names: set[str] = set()
        for query, row in rows.items():
            _fail(set(row) == {"query", "gallery", "positive", "visit", "target_visit"})
            gallery = row["gallery"]
            _fail(isinstance(gallery, list) and len(gallery) >= 5 and len(gallery) == len(set(gallery)))
            names = [query, *gallery]
            _fail(all(isinstance(n, str) and ID_RE.fullmatch(n) for n in names))
            _fail(row["positive"] in gallery and type(row["visit"]) is int and row["target_visit"] == row["visit"] + 1)
            _fail(all(Path(n).suffix.lower() in IMAGE_EXTS for n in names))
            _fail(not (all_names & set(names)))
            all_names.update(names)
            score = scores[query]
            _fail(set(score) == {"query", "positive_index", "scores"} and score["positive_index"] == gallery.index(row["positive"]))
            vector = np.asarray(score["scores"].get("dinov2"))
            _fail(vector.shape == (len(gallery),) and np.isfinite(vector).all())
        _fail(all_names == receipts.keys())
        for name in all_names:
            receipt = receipts[name]
            _fail(set(receipt) == {"image", "sha256", "image_path", "feature_path"})
            _fail(receipt["image"] == name and HEX_RE.fullmatch(receipt["sha256"]))
            _fail(receipt["image_path"] == f"images/{name}" and receipt["feature_path"] == f"features/{name}.npz")
            image_paths[name] = _inside(root, receipt["image_path"])
            feature_paths[name] = _inside(root, receipt["feature_path"])
            _fail(image_paths[name].is_file() and feature_paths[name].is_file())
            expected_files.update((image_paths[name], feature_paths[name]))
        _allowed_tree(root, expected_files)
        for name, path in feature_paths.items():
            with np.load(path, allow_pickle=False) as pack:
                _fail(set(pack.files) == {"sha256", "dinov2"})
                _fail(str(pack["sha256"].item()) == receipts[name]["sha256"])
                vector = pack["dinov2"]
                _fail(vector.dtype == np.float32 and vector.shape == (384,) and np.isfinite(vector).all())
                _fail(math.isclose(float(np.linalg.norm(vector)), 1.0, rel_tol=1e-5, abs_tol=1e-5))
        return Runtime(root, rows, receipts, scores, image_paths, feature_paths)
    except RuntimeErrorSafe:
        raise
    except Exception:
        raise RuntimeErrorSafe("Approved Validation runtime is missing or invalid.") from None


def image_bytes(runtime: Runtime, image_id: str) -> bytes:
    _fail(image_id in runtime.images)
    data = runtime.images[image_id].read_bytes()
    _fail(_digest(data) == runtime.receipts[image_id]["sha256"])
    return data
