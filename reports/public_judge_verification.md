# Historical Public Judge Mode verification snapshot — 6 December 2026

**Evidence age and scope:** This is a historical local verification record from a release-candidate checkout, not a fresh test of the current `main` commit. The `main` SHA cited in the original snapshot was `086d539db51dcb3f78c983b7773f7a36aa5da477`; `main` has since advanced through documentation and CI changes. At the time of testing, the checkout was based on rewritten commit `6369cab0edb4f11ff97a6ffc9e5b9b2513bcb4e2` and contained release-candidate changes that were uncommitted. Testing used loopback only. Results below must not be represented as a current-commit browser/model run or a fresh-install verification. The separate current synthetic CI result is recorded in [software test results](software_test_results.md).

| Check | Observed result |
|---|---|
| Public mode suite | 6 passed, 0 failed. Real CPU DINOv2; all nine gallery vectors independently re-encoded; all three queries checked against an independent matrix calculation, absolute tolerance 1e-6 on the scores. |
| Existing loader regression suite | 15 passed, 0 failed, 3 skipped. File and directory symlink creation unavailable; junction test explicitly skipped by the existing suite. |
| Runtime failures | Missing/wrong root, missing/incorrect pin, signed descriptor with extra answer fields, corrupt or missing PNG, invalid query identifier, missing model all rejected. |
| Research reads | A Python audit hook monitored open, listdir and scandir during a real public load and search. Zero reads under the private research workspace. OS ACL and native-code isolation require separate verification under the serving account. |
| Browser and startup | Loopback health returned HTTP 200 and ok. Playwright/Chrome opened independent 1280px and 390px sessions, selected different queries, decoded one query and five result images in each, and displayed their distinct expected scores. Repeat search and all three navigation sections worked. No browser page errors or reveal control observed. |
| Visual source regression | Release styles.css matches Git HEAD. The browser animation function and the entire remaining render tail match HEAD. Input labels, privacy context and result heading changed. The reveal button, badges, callback and detailed exception display were removed. No pixel-diff or animation frame-time benchmark was conducted. |

### Observed rankings

| Query | Candidates | First through fifth, in descending cosine similarity |
|---|---:|---|
| query-01 | 9 | tile-09 0.916463, tile-01 0.864256, tile-02 0.862564, tile-08 0.861754, tile-07 0.822703 |
| query-02 | 9 | tile-04 0.914760, tile-09 0.899828, tile-02 0.898211, tile-03 0.895843, tile-08 0.844134 |
| query-03 | 9 | tile-08 0.923339, tile-01 0.895728, tile-02 0.860243, tile-09 0.858206, tile-07 0.857795 |

The first isolated-environment test attempt had two import errors because Pillow was available only in the base Python environment. The local judge environment now includes the already installed Pillow files. An initial browser assertion comparing the sessions failed when the search immediately followed selection. The final test waits for the selected query preview to change before submitting, then checks each session against its backend scores. Rapid submission before the preview updates was not independently validated.

### Release file inventory

Modified this task: README.md, dashboard/README.md, dashboard/app.py, dashboard/retrieval_service.py, Dockerfile, .dockerignore and DEPLOYMENT.md. The latter three already existed as local untracked deployment work. requirements-dashboard.txt had an earlier uncommitted change and was left intact.

Added: .gitignore, Start-Judge.ps1, requirements-judge.txt, build_public_demo.py, dashboard/public_runtime.py, tests/test_public_judge.py, tests/browser_judge.py, reports/public_judge_verification.md. Generated under public_demo: bundle.json, gallery.npy, query-01.png, query-02.png, query-03.png, tile-01.png, tile-02.png, tile-03.png, tile-04.png, tile-05.png, tile-06.png, tile-07.png, tile-08.png, tile-09.png. No tracked files deleted.

Local-only runtime directories: .judge-venv holds the prepared Python environment, and .judge-model holds config.json, preprocessor_config.json and model.safetensors. Only the generic upstream model files and installed software were reused. No research dataset or research features were copied. These directories are ignored by Git and excluded from Docker build context.

The upstream model declares Apache-2.0. Installed distribution metadata and packaged notices were checked for Streamlit, Transformers, Safetensors, NumPy, Pillow and Torch. Streamlit and Transformers declare Apache-2.0, Safetensors includes its Apache license, Pillow declares MIT-CMU, and NumPy and Torch include multiple component licenses. Keep upstream notices with any future software distribution and review the full distribution before shipping binaries. This local candidate distributes no dependency or model binaries via Git.

The prepared Windows environment uses NumPy 2.5.5. The pre-existing dashboard requirements pin 2.5.4; the container was not built or tested. Windows-account isolation, external authentication, direct image URL denial, tunnel WebSocket/reconnect behavior and owner review of the bundle pin remain open. See DEPLOYMENT.md for the separate approval and verification procedure.

### Finalization checks — 6 December 2026

- **Historical result (6 December 2026; not rerun on current `main`)** full offline suite: 26 tests, 23 passed, 0 failed, 3 skipped, 69.354 seconds. The three skips were file-symlink creation, directory-symlink creation, and junction creation. The real synthetic search and ranking tests passed.
- **Historical result (6 December 2026)** the whitespace diff check passed after normalizing README line endings.
- **Historical result (6 December 2026)** existing-file verification passed for all three pinned DINOv2-small files; local model hashes matched the loader's pinned hashes. A fresh network download and fresh dependency installation remain untested.
- **Historical result (6 December 2026)** README contained the Evaluation, who benefits / who could be harmed, another-month plan, and AI-tool disclosure sections required by the event description.
- **Historical release-candidate note (6 December 2026)** a model preparation helper, SVG exports, and a local Devpost description draft were recorded at that time. The draft and internal release audit reports were excluded by `.gitignore`.
- **Historical release-candidate note (6 December 2026)** a seven-slide presentation draft was recorded as a working draft at that time; this line is not a statement about the current owner-approved presentation.
- The local branch was reported as aligned to the rewritten GitHub main at that time, and release-candidate working-tree changes were preserved.
- A local release commit was reported as `fa833fd39f8317ef1bf0fd6ad2653c88daac52ff`, parented to rewritten main. No content push, deploy, tunnel, or Devpost submission was made at that time.

Remaining release gates: owner approval to publish the exact candidate content; external judge access or owner-provided video of at least 60 seconds; confirmation of student eligibility; fresh-install and external access testing; Windows account isolation; Docker remains untested; Independent Test remains unresolved; customer discovery evidence is not available; logo scalability and formal accessibility review remain unverified.
