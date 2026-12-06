"""Offline release checks against original synthetic images and the real CPU encoder."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dashboard"))
import public_runtime as public
import retrieval_service as service

PIN = "c84bba2d78fe4c387ce72c6a960ad1bc383714f48cdcf62c3304e6b6c422d520"


class PublicJudgeTests(unittest.TestCase):
    def test_real_rankings(self):
        runtime = public.load(public.BUNDLE, PIN)
        encode = public.encoder()
        gallery = np.stack([encode(public.decode(runtime.images[n])) for n in runtime.gallery])
        np.testing.assert_allclose(gallery, runtime.vectors, rtol=1e-5, atol=1e-6)
        for name in runtime.queries:
            v = encode(service.get_query_image(runtime, name))
            self.assertEqual(v.shape, (384,))
            scores = gallery @ v
            order = np.argsort(-scores, kind="stable")[:5]
            ranked = service.rank(runtime, name, encode)
            self.assertEqual([n for n, _ in ranked], [runtime.gallery[i] for i in order])
            np.testing.assert_allclose([s for _, s in ranked], scores[order], rtol=0, atol=1e-6)
            matches = service.top5(runtime, name, encode)
            self.assertEqual([m.rank for m in matches], [1, 2, 3, 4, 5])
            self.assertTrue(all(m.image.mode == "RGB" for m in matches))
            print(name, "candidates", len(gallery), ranked)

    def test_no_research_reads_during_real_search(self):
        import os
        forbidden = os.path.normcase(str(ROOT.parent / "LESIONLINK"))
        active = True
        violations = []

        def observe(event, args):
            if active and event in {"open", "os.listdir", "os.scandir"} and args and isinstance(args[0], (str, bytes)):
                path = os.path.normcase(os.path.abspath(os.fsdecode(args[0])))
                if path == forbidden or path.startswith(forbidden + os.sep):
                    violations.append(event)
                    raise AssertionError("Attempt to read the private research workspace")

        sys.addaudithook(observe)
        try:
            runtime = public.load(public.BUNDLE, PIN)
            ranked = service.rank(runtime, runtime.queries[0], public.encoder())
            self.assertEqual(len(ranked), 5)
        finally:
            active = False
        self.assertEqual(violations, [])
        self.assertFalse(hasattr(service, "runtime_loader"))

    def test_root_and_pin(self):
        for root, pin in [("", PIN), (public.RELEASE, PIN), (public.BUNDLE, ""), (public.BUNDLE, "0"*64)]:
            with self.subTest(root=root), self.assertRaises(public.IntegrityError):
                public.load(root, pin)

    def test_rejects_extra_fields_missing_assets_and_bad_image(self):
        with tempfile.TemporaryDirectory() as tmp:
            bundle = Path(tmp) / "demo"
            shutil.copytree(public.BUNDLE, bundle)
            with patch.object(public, "BUNDLE", bundle):
                file = bundle / "bundle.json"
                descriptor = json.loads(file.read_bytes())
                for field in ("positive", "positive_index"):
                    raw = json.dumps({**descriptor, field: "example"}).encode()
                    file.write_bytes(raw)
                    with self.assertRaises(public.IntegrityError):
                        public.load(bundle, hashlib.sha256(raw).hexdigest())
                image = bundle / "query-01.png"
                image.write_bytes(b"invalid")
                descriptor["images"]["query-01"] = hashlib.sha256(b"invalid").hexdigest()
                raw = json.dumps(descriptor).encode()
                file.write_bytes(raw)
                for remove in [False, True]:
                    if remove:
                        image.unlink()
                    with self.assertRaises(public.IntegrityError):
                        public.load(bundle, hashlib.sha256(raw).hexdigest())

    def test_rejects_unapproved_bundle_variants(self):
        variants = ("wrong_shape", "nonfinite", "missing_features", "extra_file",
                    "unknown_id", "traversal", "bad_json", "wrong_size")
        for variant in variants:
            with self.subTest(variant=variant), tempfile.TemporaryDirectory() as tmp:
                bundle = Path(tmp) / "public_demo"
                shutil.copytree(public.BUNDLE, bundle)
                descriptor_path = bundle / "bundle.json"
                desc = json.loads(descriptor_path.read_bytes())
                feature = bundle / "gallery.npy"
                if variant in ("wrong_shape", "nonfinite"):
                    values = np.load(feature)
                    if variant == "nonfinite":
                        values[0, 0] = np.nan
                    else:
                        values = values[:, :-1]
                    np.save(feature, values)
                    desc["gallery_sha256"] = hashlib.sha256(feature.read_bytes()).hexdigest()
                elif variant == "missing_features":
                    feature.unlink()
                elif variant == "extra_file":
                    (bundle / "unexpected.txt").touch()
                elif variant in ("unknown_id", "traversal"):
                    key = "query-99" if variant == "unknown_id" else "../query-01"
                    desc["images"][key] = desc["images"].pop("query-01")
                    if variant == "unknown_id":
                        (bundle / "query-01.png").rename(bundle / "query-99.png")
                elif variant == "wrong_size":
                    image = bundle / "query-01.png"
                    public.decode(image.read_bytes()).resize((16, 16)).save(image)
                    desc["images"]["query-01"] = hashlib.sha256(image.read_bytes()).hexdigest()
                raw = b"{" if variant == "bad_json" else json.dumps(desc).encode()
                descriptor_path.write_bytes(raw)
                with patch.object(public, "BUNDLE", bundle), self.assertRaises(public.IntegrityError):
                    public.load(bundle, hashlib.sha256(raw).hexdigest())

    def test_generated_pixels(self):
        sys.path.insert(0, str(ROOT))
        from build_public_demo import texture
        runtime = public.load(public.BUNDLE, PIN)
        for names, seed in ((runtime.queries, 100), (runtime.gallery, 200)):
            for offset, name in enumerate(names):
                np.testing.assert_array_equal(public.decode(runtime.images[name]), texture(seed + offset))

    def test_missing_model(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(public, "MODEL", Path(tmp)):
            with self.assertRaisesRegex(public.IntegrityError, "offline DINOv2 encoder"):
                public.encoder()

    def test_public_surface(self):
        runtime = public.load(public.BUNDLE, PIN)
        with self.assertRaises(public.IntegrityError):
            service.get_query_image(runtime, "../unknown")
        self.assertFalse(hasattr(service, "reveal_ground_truth"))
        self.assertEqual(set(vars(runtime)), {"images", "queries", "gallery", "vectors"})
        for name in ["app.py", "public_runtime.py", "retrieval_service.py"]:
            source = (ROOT / "dashboard" / name).read_text(encoding="utf8").lower()
            for forbidden in ("request_truth", "reveal_ground_truth", "positive_index", "validation_runtime_loader"):
                self.assertNotIn(forbidden, source)

    def test_public_ui_withholds_unverified_clinical_metrics(self):
        source = (ROOT / "dashboard" / "app.py").read_text(encoding="utf8")
        for value in (
            "63.5", "86.2", "0.7342", "73.3", "92.7", "0.8159",
            "2,135", "74,317", "0.17596", "0.94289911",
            "72.25", "92.40", "0.8098", "66.02", "42.87", "12.27",
        ):
            self.assertNotIn(value, source)
        self.assertIn("No numerical clinical-performance result is displayed.", source)
        self.assertIn("were not available in the permitted public staging files", source)
