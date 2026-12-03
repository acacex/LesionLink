# LesionLink

Patient specific retrieval of the same skin lesion across follow up visits.

LesionLink is a research prototype for a practical review task: given a dermoscopic image from an earlier visit, find likely corresponding images from the participant's next visit. It is intended for hackathon judges, clinical researchers, and developers evaluating longitudinal image retrieval. It is not a skin cancer detector, diagnostic system, or substitute for clinical assessment.

## What the demo does

The Streamlit dashboard uses approved Validation cases. A reviewer:

1. Chooses an anonymized Validation demo case.
2. Views the earlier visit image (T).
3. Selects **Find Similar Images**.
4. Reviews five ranked candidate images from the same participant's eligible next visit (T+1).

The dashboard shows visual similarity for review. The optional ground-truth control is hidden until the reviewer asks to reveal it. A rank or similarity score is not diagnostic confidence and does not prove lesion identity.

## Retrieval method

The primary method uses the frozen DINOv2-small vision encoder. The published processor converts an RGB image to a 224 × 224 crop after resizing the short edge to 256 pixels, rescales and normalizes it with ImageNet statistics, and extracts the unit-normalized CLS feature. Query and gallery features are compared with cosine similarity, implemented as a dot product of the normalized vectors. Candidates are ranked with stable descending order.

The service restricts each query to its participant-specific Validation gallery. At startup it validates the frozen manifest, receipts, feature coverage, gallery alignment, and saved score ledger. During a search it reads the selected query and gallery features, verifies the recomputed score vector against the saved Validation scores, and decodes only the images needed for the displayed Top-5. Image bytes are checked against their recorded SHA-256 receipts before display.

Histogram and ORB are retained as comparison baselines. They use the same Validation query and gallery definitions.

## Verified Validation results

The frozen Validation run contains 2,135 queries from 47 contributing participants and 74,317 query-candidate comparisons. The following figures are recorded in `reports/baseline_execution_report.md` and `results/validation_metrics.csv`:

| Method | Recall@1 | Recall@5 | MRR |
|---|---:|---:|---:|
| DINOv2-small, micro | 63.5% | 86.2% | 0.7342 |
| DINOv2-small, participant macro | 73.3% | 92.7% | 0.8159 |
| Histogram, micro | 37.8% | 68.6% | 0.5183 |
| ORB, micro | 11.7% | 35.5% | 0.2462 |

The selected DINOv2 configuration's participant-macro MRR gain over Histogram is 0.17596, with a 95% participant-bootstrap interval of 0.14088 to 0.21334. Validation thresholds were fitted on Validation negatives; the DINOv2 threshold is 0.94289911. These are retrieval measures, not clinical outcomes.

## Independent Test status

Do not treat the Independent Test figures currently present in older reports and CSVs as publication-ready verified results. The repository records a Test score hash and aggregate Test tables, but the original Test scoring provenance does not contain the recovery-script hash. The later model-selection evidence states that full held-out evaluation remained blocked by pixel availability and that no held-out ranking was used for model selection. These records cannot be combined into one verified claim.

For a public submission, describe Independent Test evaluation as unresolved until the project owner reconciles the score artifacts and recovery provenance. The blocking evidence is recorded in `reports/model_selection_decision.md` and `reports/image_inventory_reconciliation.md`; the frozen selection record is `configs/validation_selection_phase11.json`. The score and provenance artifacts are retained at `data/manifests/test_phase11/test_scores.jsonl` and `data/manifests/test_phase11/test_score_provenance.json`, but they do not remove the documented pixel-availability block or the missing recovery-script hash. The dashboard labels those historical figures as held-out results and does not score Test cases.

## Run locally

The dashboard is local-only at runtime. It does not make outbound network calls. Clinical images, manifests, receipts, feature caches, and model weights must already be available through the approved local setup; they are not public demo assets.

Set `LESIONLINK_RUNTIME_ROOT` to the path of a dedicated, independently approved private Validation-only runtime bundle. The bundle must follow `lesionlink-validation-bundle-v1` and contain only its approved Validation manifest, receipts, score ledger, images, and feature files. It must not point to the full original project or a mixed Validation/Test directory. No private runtime assets are included in this public copy or GitHub.

Set `LESIONLINK_RUNTIME_DESCRIPTOR_SHA256` to the independently supplied SHA-256 of that bundle's `bundle.json`. The loader hashes `bundle.json` before parsing it and rejects missing, malformed, or mismatched values. The expected hash must come from the approved bundle verification process; a hash stored inside `bundle.json` is not trusted.

### Runtime loader security status

The current synthetic security coverage includes 15 passed tests and Python-level file-access instrumentation. Three filesystem-link cases remain skipped or unverified: file symlink creation was unavailable, directory symlink creation was unavailable, and Windows junction metadata was not fully confirmed. The junction escape behavior itself passed; file and directory symlink tests were not run, and Windows reparse-point metadata was not confirmed. OS-level filesystem isolation is not fully verified, and these results do not constitute a formal security guarantee.

Running the Dashboard requires a separate private Validation-only runtime bundle. Its `bundle.json` descriptor hash must come from an independent approval process. No private runtime assets are included in GitHub.

`dashboard/app.py` imports Streamlit and the local `retrieval_service.py`. The service imports NumPy and Pillow. `requirements-dashboard.txt` pins Streamlit only; it does not install those research-environment libraries. The repository records Streamlit 1.68.0 in `requirements-dashboard.txt`, and NumPy 2.5.4 plus Pillow 13.0.0 in `requirements.txt` and `configs/validation_selection_phase11.json`.

From the repository root on Windows PowerShell, install those dashboard dependencies explicitly:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install numpy==2.5.4 Pillow==13.0.0
python -m pip install -r requirements-dashboard.txt
$env:STREAMLIT_BROWSER_GATHER_USAGE_STATS="false"
$env:STREAMLIT_SERVER_FILE_WATCHER_TYPE="none"
streamlit run dashboard/app.py --server.address 127.0.0.1 --server.port 8501 --server.headless true
```

Open `http://127.0.0.1:8501`. Use Python `>=3.12`; the dashboard was recorded on Python 3.14 on Windows, and NumPy 2.5.4 requires Python >=3.12. Pillow 13.0.0 requires Python >=3.11. The ML and evaluation environment is separate: `requirements.txt` and `configs/validation_runtime_requirements.txt` contain the model, PyTorch, Transformers, OpenCV, and evaluation pins. Those files describe the research environment and are not required by the dashboard service after approved local features and images are present. Do not replace protected ML packages to install Streamlit.

## Validation reproducibility boundary

This public source copy does not include the Validation scripts, clinical images, manifests, receipts, feature caches, embeddings, or model weights. Reproducing the Validation run requires the project owner’s approved private runtime bundle and the separate ML/evaluation environment. The Dashboard itself only reuses approved precomputed Validation artifacts and does not run Test evaluation.

The frozen Validation manifest SHA-256 is

`b68d6cd78a02632629e3247c0b364a17d7bca33d08634f4344ee33b4932810f8`. The dashboard reuses this Validation ledger and does not run Test evaluation.

## Attribution and licences

Dataset: Ghahari, Nima, Caffery, Liam, Betz-Stablein, Brigid, Mothershaw, Adam, Jayasinghe, Dilki, Primiero, Clare, Chandra, Shekhar S., Torrano, Joachim, Soyer, H. Peter and Janda, Monika (2025). *A longitudinal dataset of tile and corresponding dermoscopic images with metadata for identifying skin cancers*. The University of Queensland. DOI: [10.48610/a13deaf](https://doi.org/10.48610/a13deaf). UQ records the dataset as Open Access with Permitted Re-use with Acknowledgement. The dataset terms are separate from the article licence.

Dataset article: Ghahari et al. (2025), *Scientific Data* 12, 1602, DOI [10.1038/s41597-025-05880-2](https://doi.org/10.1038/s41597-025-05880-2). The article record identifies a CC BY-NC-ND 4.0 licence. The authors' extraction code is [Longitudinal_skin_images](https://github.com/Nimaghahari/Longitudinal_skin_images).

Model: Meta AI, [DINOv2-small](https://huggingface.co/facebook/dinov2-small), revision `ed25f3a31f01632728cabb09d1542f84ab7b0056`, Apache-2.0. Recorded checkpoint SHA-256: `ae1e99fcefd534ed978cdeb8326f08030c96e28a7b81ffcbc98a857c84d14be1`.

LesionLink source code and evaluation scripts are part of this repository. Keep the UQ dataset citation and the model attribution with any public derivative or research output.

## Limitations and safety

- The system was developed and evaluated retrospectively on one longitudinal research dataset.
- Validation performance does not establish prospective clinical utility, generalisation, or patient benefit.
- Image quality, acquisition conditions, visit spacing, lesion appearance, and gallery composition can change retrieval quality.
- False matches and missed matches are expected failure modes.
- Participant-restricted galleries reduce cross-person confusion in this protocol but do not solve identity or clinical risk in other settings.
- All candidates require human review. Do not use LesionLink to diagnose skin cancer or to make treatment decisions.

Do not publish clinical images, participant identifiers, raw manifests, absolute paths, image receipts, feature caches, or model weights in a public repository. Confirm the dataset acknowledgement terms and resolve the Independent Test provenance discrepancy before submission.
