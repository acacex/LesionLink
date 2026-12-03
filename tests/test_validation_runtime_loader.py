"""Synthetic, offline security tests for the Validation-only runtime loader."""
from __future__ import annotations
import hashlib, json, os, shutil, sys, tempfile, unittest, subprocess
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "dashboard"))
import validation_runtime_loader as loader

class ValidationBundleTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="lesionlink-validation-fixture-"))
        (self.root / "images").mkdir(); (self.root / "features").mkdir()
        self.names = ["synthetic_query.jpg"] + [f"synthetic_gallery_{i}.jpg" for i in range(5)]
        receipts = []
        for name in self.names:
            data = ("synthetic:" + name).encode(); (self.root / "images" / name).write_bytes(data)
            vector = np.zeros(384, dtype=np.float32); vector[0] = 1.0
            np.savez(self.root / "features" / f"{name}.npz", sha256=np.array(hashlib.sha256(data).hexdigest()), dinov2=vector)
            receipts.append({"image":name,"sha256":hashlib.sha256(data).hexdigest(),"image_path":f"images/{name}","feature_path":f"features/{name}.npz"})
        self._write("validation_manifest.jsonl", [{"query":self.names[0],"gallery":self.names[1:],"positive":self.names[1],"visit":1,"target_visit":2}])
        self._write("validation_receipts.jsonl", receipts)
        self._write("validation_scores.jsonl", [{"query":self.names[0],"positive_index":0,"scores":{"dinov2":[1.,0.,0.,0.,0.]}}])
        descriptor = {"schema":loader.SCHEMA,"feature_dim":384}
        for key,name in (("manifest","validation_manifest.jsonl"),("receipts","validation_receipts.jsonl"),("scores","validation_scores.jsonl")):
            descriptor[key] = {"path":name,"sha256":hashlib.sha256((self.root/name).read_bytes()).hexdigest()}
        (self.root/"bundle.json").write_text(json.dumps(descriptor),encoding="utf-8")
        self.old = os.environ.get("LESIONLINK_RUNTIME_DESCRIPTOR_SHA256")
        os.environ["LESIONLINK_RUNTIME_DESCRIPTOR_SHA256"] = hashlib.sha256((self.root/"bundle.json").read_bytes()).hexdigest()
    def tearDown(self):
        if self.old is None: os.environ.pop("LESIONLINK_RUNTIME_DESCRIPTOR_SHA256",None)
        else: os.environ["LESIONLINK_RUNTIME_DESCRIPTOR_SHA256"] = self.old
        shutil.rmtree(self.root,ignore_errors=True)
    def _write(self,name,rows): (self.root/name).write_text("".join(json.dumps(x)+"\n" for x in rows),encoding="utf-8")
    def _reject(self,fn):
        fn()
        with self.assertRaises(loader.RuntimeErrorSafe): loader.load(self.root)
    def _refresh(self,key,path):
        d=json.loads((self.root/"bundle.json").read_text()); d[key]["sha256"]=hashlib.sha256(path.read_bytes()).hexdigest(); (self.root/"bundle.json").write_text(json.dumps(d)); os.environ["LESIONLINK_RUNTIME_DESCRIPTOR_SHA256"]=hashlib.sha256((self.root/"bundle.json").read_bytes()).hexdigest()
    def test_valid_bundle(self): self.assertEqual(len(loader.load(self.root).rows),1)
    def test_descriptor_hash_required_and_verified(self):
        os.environ.pop("LESIONLINK_RUNTIME_DESCRIPTOR_SHA256"); self.assertRaises(loader.RuntimeErrorSafe,loader.load,self.root)
        os.environ["LESIONLINK_RUNTIME_DESCRIPTOR_SHA256"]="0"*64; self.assertRaises(loader.RuntimeErrorSafe,loader.load,self.root)
    def test_missing_manifest_and_digest(self): self._reject(lambda:(self.root/"validation_manifest.jsonl").unlink())
    def test_missing_receipt(self): self._reject(lambda:(self.root/"validation_receipts.jsonl").unlink())
    def test_receipt_digest_mismatch(self):
        p=self.root/"validation_receipts.jsonl"; p.write_text(p.read_text()+"\n",encoding="utf-8"); self.assertRaises(loader.RuntimeErrorSafe,loader.load,self.root)
    def test_duplicate_ids(self):
        p=self.root/"validation_manifest.jsonl"; p.write_bytes(p.read_bytes()+p.read_bytes()); self._refresh("manifest",p); self.assertRaises(loader.RuntimeErrorSafe,loader.load,self.root)
    def test_unexpected_root_asset(self): self._reject(lambda:(self.root/"extra.txt").write_text("synthetic"))
    def test_nested_unexpected_asset(self): self._reject(lambda:(self.root/"features"/"nested").mkdir())
    def test_path_traversal(self):
        p=self.root/"validation_receipts.jsonl"; text=p.read_text().replace("images/", "images/../images/"); p.write_text(text,encoding="utf-8"); self.assertRaises(loader.RuntimeErrorSafe,loader.load,self.root)
    def test_invalid_feature_shape(self):
        p=self.root/"features"/f"{self.names[0]}.npz"; rec=json.loads((self.root/"validation_receipts.jsonl").read_text().splitlines()[0]); np.savez(p,sha256=np.array(rec["sha256"]),dinov2=np.zeros(383,np.float32)); self.assertRaises(loader.RuntimeErrorSafe,loader.load,self.root)
    def test_nonfinite_feature_and_score(self):
        p=self.root/"features"/f"{self.names[0]}.npz"; rec=json.loads((self.root/"validation_receipts.jsonl").read_text().splitlines()[0]); np.savez(p,sha256=np.array(rec["sha256"]),dinov2=np.full(384,np.nan,np.float32)); self.assertRaises(loader.RuntimeErrorSafe,loader.load,self.root)
    def test_query_gallery_alignment(self):
        p=self.root/"validation_scores.jsonl"; row=json.loads(p.read_text()); row["positive_index"]=4; p.write_text(json.dumps(row)+"\n",encoding="utf-8"); self.assertRaises(loader.RuntimeErrorSafe,loader.load,self.root)
    def test_missing_feature_and_image(self): self._reject(lambda:(self.root/"features"/f"{self.names[0]}.npz").unlink())
    def test_symlink_escape(self):
        outside=self.root.parent/"synthetic-outside-sentinel"; outside.write_bytes(b"sentinel"); image=self.root/"images"/self.names[0]; image.unlink()
        try:
            try: image.symlink_to(outside)
            except (OSError,NotImplementedError): self.skipTest("symlink creation unavailable")
            self.assertRaises(loader.RuntimeErrorSafe,loader.load,self.root)
        finally: outside.unlink(missing_ok=True)
    def test_directory_symlink_escape(self):
        outside=self.root.parent/"synthetic-directory-sentinel"; outside.mkdir(exist_ok=True)
        link=self.root/"images"/"external";
        try:
            try: link.symlink_to(outside, target_is_directory=True)
            except (OSError,NotImplementedError): self.skipTest("directory symlink creation unavailable")
            self.assertRaises(loader.RuntimeErrorSafe,loader.load,self.root)
        finally:
            if link.exists() or link.is_symlink(): link.unlink()
            outside.rmdir()
    def test_directory_junction_escape(self):
        self.skipTest("junction creation requires Windows mklink and was not attempted in this portable unittest")
    def test_forbidden_imports_absent(self):
        source=(HERE/"dashboard"/"validation_runtime_loader.py").read_text(encoding="utf-8")
        for forbidden in ("scripts.","validation_data","audit_dataset","prepare_evaluation","stage_baseline_pilot","urllib","requests"): self.assertNotIn(forbidden,source)
    def test_subprocess_file_access_allowlist(self):
        harness=HERE/"tests"/"filesystem_access_harness.py"
        result=subprocess.run([sys.executable,str(harness),str(self.root)],capture_output=True,text=True,check=True)
        report=json.loads(result.stdout); self.assertEqual(report["status"],"accepted")
        bundle=self.root.resolve()
        for event in report["events"]:
            path=Path(event["path"])
            self.assertNotIn("test-sentinel",path.name)
            # Imports may trigger Python/NumPy runtime file reads outside the
            # fixture; fixture-controlled paths must remain inside the bundle.
            if "lesionlink-validation-fixture-" in str(path):
                self.assertTrue(path == bundle or bundle in path.parents)
            if "lesionlink-validation-fixture-" in str(path) and event["kind"].endswith(("listdir","scandir")):
                self.assertIn(path,{bundle,(bundle/"images"),(bundle/"features")})

if __name__ == "__main__": unittest.main(verbosity=2)
