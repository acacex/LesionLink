"""Rebuild the original, nonmedical public demo using the pinned local CPU encoder."""
from hashlib import sha256
import json
from math import pi
from pathlib import Path
import sys
import tempfile

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent / "dashboard"))
import public_runtime as public


def texture(seed):
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[-1:1:320j, -1:1:320j]
    angle, phase = rng.uniform(0, pi, 2)
    axis = x * np.cos(angle) + y * np.sin(angle)
    radius = np.hypot(x - rng.uniform(-.5, .5), y - rng.uniform(-.5, .5))
    a = np.sin(axis * rng.uniform(6, 18) + 2 * np.sin(radius * 5) + phase)
    b = np.cos(radius * rng.uniform(9, 23) + phase)
    shade = np.clip(.5 + .27 * a + .19 * b + rng.normal(0, .018, x.shape), 0, 1)
    dark = rng.uniform(20, 85, 3)
    light = rng.uniform(145, 245, 3)
    return Image.fromarray((dark + shade[..., None] * (light - dark)).astype(np.uint8))


def main():
    encode = public.encoder()
    if public.BUNDLE.exists():
        raise SystemExit("Output already exists. Rebuild in a fresh release copy.")
    with tempfile.TemporaryDirectory(dir=public.RELEASE) as temp:
        output = Path(temp) / "public_demo"
        output.mkdir()
        images, vectors = {}, []
        for group, count, start in (("query", 3, 100), ("tile", 9, 200)):
            for i in range(count):
                name = f"{group}-{i + 1:02}"
                image = texture(start + i)
                path = output / (name + ".png")
                image.save(path)
                images[name] = sha256(path.read_bytes()).hexdigest()
                if group == "tile":
                    vectors.append(encode(image))
        feature = output / "gallery.npy"
        np.save(feature, np.stack(vectors), allow_pickle=False)
        metadata = dict(schema=public.SCHEMA, revision=public.REVISION, images=images,
                        gallery_sha256=sha256(feature.read_bytes()).hexdigest())
        descriptor = json.dumps(metadata, sort_keys=True, indent=2).encode() + b"\n"
        (output / "bundle.json").write_bytes(descriptor)
        output.rename(public.BUNDLE)
        print("Bundle SHA-256:", sha256(descriptor).hexdigest())


if __name__ == "__main__":
    main()
