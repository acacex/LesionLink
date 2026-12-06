# Public Judge Mode — local release candidate

From an ordinary PowerShell session on this machine:

~~~powershell
# From the root of the prepared release checkout:
.\Start-Judge.ps1
~~~

Open http://127.0.0.1:18501 and stop the server with Ctrl+C. The launcher uses .judge-venv\Scripts\python.exe in isolated mode. It sets LESIONLINK_RUNTIME_ROOT to this checkout's public_demo directory and LESIONLINK_RUNTIME_DESCRIPTOR_SHA256 to c84bba2d78fe4c387ce72c6a960ad1bc383714f48cdcf62c3304e6b6c422d520. The loader accepts only this release's fixed directory and answer-free schema. Obtain a separately reviewed pin for any replacement release. Restart the process to replace cached assets.

The offline CPU model lives under .judge-model in the release root. The launcher disables telemetry and model downloads and binds only to loopback. CORS and XSRF remain enabled. A fresh machine needs its own compatible Python 3.14 environment and the separately provisioned, verified upstream model files. Local dependency and model directories are excluded from Git and the Docker build context.

## Data and reproducibility

build_public_demo.py creates three query PNGs and nine gallery PNGs. They are original seeded sinusoidal textures, 320 by 320 RGB, generated entirely from equations and random noise. No source photos, research identifiers, answers or research vectors are used. Public exposure still requires the owner's release approval.

The descriptor records the model revision, the hash of every PNG and the SHA-256 of gallery.npy. Rows in that float32 matrix follow the sorted tile identifiers. The matrix has shape (9, 384). No rankings or saved score ledgers are packaged. A live query uses its verified PNG, bicubic resize of shortest edge to 256, 224-square center crop, rescale by 1/255, ImageNet channel means and standard deviations, followed by ViT-S/14 and a unit-normalized CLS vector. Every search computes nine dot products and a stable descending Top-5. Startup verifies and retains the small bundle in memory. Streamlit caches the bundle by explicit root and pin, and caches the read-only encoder per process. Results live in the individual browser session.

The model is facebook/dinov2-small at ed25f3a31f01632728cabb09d1542f84ab7b0056, licensed Apache-2.0. public_runtime.py verifies config.json, preprocessor_config.json and model.safetensors before model initialization. Checkpoint SHA-256 is ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1. CPU inference uses the locally available Transformers 4.57.6 processor in explicit slow mode, Torch 2.15.0, NumPy 2.5.5 and Pillow 13.0.0. The original research selection records a different GPU software stack. This release reproduces the feature definition and tests demo score consistency independently. The demo supplies no clinical performance estimates. [Upstream model](https://huggingface.co/facebook/dinov2-small/tree/ed25f3a31f01632728cabb09d1542f84ab7b0056)

To rebuild, run the generator in a fresh release directory without public_demo, using the same prepared model and dependencies. It refuses to overwrite a bundle. Approve the resulting fingerprint independently. The legacy validation_runtime_loader.py and its tests are retained for regression testing only. The public service has no import path to the old loader. The Windows PowerShell launch is the locally tested target; container deployment is not part of this release candidate.

## Local verification

~~~powershell
# From the root of the prepared release checkout:
$env:HF_HUB_OFFLINE = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
.\.judge-venv\Scripts\python.exe -B -m unittest discover -s tests -v
~~~

tests/browser_judge.py is a separate loopback-only check using a QA Python with Playwright and installed Chrome. It starts its own Streamlit process and stops it after testing. The launcher and serving environment do not require Playwright.

## Before any remote trial

Use a separate standard Windows account. Grant read/execute on release code, its prepared dependencies and the upstream model; grant read on public_demo and write only to a separate cache/temp location as needed. Confirm that account cannot list or read the research directory. A filtered Docker build context cannot enforce Windows access control. Do not open router ports. Check all interface text, original synthetic images, the reviewed build and fingerprint before authorizing exposure.

External hosting, Cloudflare authentication and account isolation require separate approval and verification. The loopback address is local to the judge's computer.

## Preparing a fresh Windows checkout

With dependency installation authorized and Python 3.14 available, run these commands from the release root.

~~~powershell
python -m venv .judge-venv
.\.judge-venv\Scripts\python.exe -m pip install -r requirements-judge.txt
~~~

Obtain the three files listed in WEIGHTS in dashboard/public_runtime.py from the pinned upstream model revision above. Place them directly in .judge-model alongside public_demo in the release root. Keep upstream notices with any distribution. The encoder verifies the model at first search. Fresh dependency installation has not been tested in this audit.

## One-time model preparation for a fresh checkout

After installing the pinned dependencies, run:

~~~powershell
.\.judge-venv\Scripts\python.exe prepare_judge_model.py
~~~

The helper downloads only the three files required by the pinned DINOv2-small revision and checks each SHA-256 before placing it in .judge-model. It refuses unexpected files and does not overwrite an existing file with a hash mismatch. The dashboard launcher then uses the local model with Hugging Face downloads disabled. The helper's existing-file verification passed in the prepared environment; a fresh dependency install and fresh network download have not yet been tested.
