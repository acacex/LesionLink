"""Download and verify the exact offline DINOv2-small files used by the judge demo.

Run once after installing requirements-judge.txt. The dashboard itself runs offline.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
import shutil
import tempfile

from huggingface_hub import hf_hub_download

ROOT = Path(__file__).resolve().parent
MODEL_DIR = ROOT / ".judge-model"
REPO_ID = "facebook/dinov2-small"
REVISION = "ed25f3a31f01632728cabb09d1542f84ab7b0056"
EXPECTED = {
    "config.json": "1809f83e3bdb1609a501a610ad4a742f4fd8ae44d72ca4aa0df52d1f2ac8628d",
    "model.safetensors": "ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1",
    "preprocessor_config.json": "14e780d86fa1861f8751f868d7f45425b5feb55c38ca26f152ca5097ab30f828",
}


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def main() -> None:
    MODEL_DIR.mkdir(exist_ok=True)
    unexpected = {p.name for p in MODEL_DIR.iterdir()} - set(EXPECTED)
    if unexpected:
        raise SystemExit(f"Refusing unexpected files in {MODEL_DIR}: {sorted(unexpected)}")

    for name, expected_hash in EXPECTED.items():
        destination = MODEL_DIR / name
        if destination.exists():
            if destination.is_symlink() or not destination.is_file():
                raise SystemExit(f"Refusing non-regular model file: {destination}")
            actual = digest(destination)
            if actual != expected_hash:
                raise SystemExit(f"Hash mismatch for existing {name}; no overwrite performed")
            print(f"VERIFIED existing {name}")
            continue

        cached = hf_hub_download(
            repo_id=REPO_ID,
            filename=name,
            revision=REVISION,
            local_files_only=False,
        )
        with tempfile.NamedTemporaryFile(dir=MODEL_DIR, prefix=".download-", delete=False) as tmp:
            temp_path = Path(tmp.name)
        try:
            shutil.copyfile(cached, temp_path)
            actual = digest(temp_path)
            if actual != expected_hash:
                raise SystemExit(f"Downloaded hash mismatch for {name}; expected {expected_hash}, got {actual}")
            temp_path.replace(destination)
        finally:
            temp_path.unlink(missing_ok=True)
        print(f"DOWNLOADED + VERIFIED {name}")

    final_names = {p.name for p in MODEL_DIR.iterdir()}
    if final_names != set(EXPECTED):
        raise SystemExit(f"Unexpected final model directory contents: {sorted(final_names)}")
    print(f"MODEL_READY revision={REVISION}")
    print("The judge launcher uses these local files with network access disabled.")


if __name__ == "__main__":
    main()
