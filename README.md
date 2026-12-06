# LesionLink

![LesionLink mark](assets/lesionlink-mark.svg)

Patient-specific retrieval of the same skin lesion across follow-up visits.

LesionLink is a research prototype for a practical review task: given a dermoscopic image from an earlier visit, rank likely corresponding images from the same participant's eligible later visit. It is intended for hackathon judges, clinical researchers, and developers evaluating longitudinal image retrieval. It is not a skin cancer detector, diagnostic system, or substitute for clinical assessment.

## What the demo does

Select one of three original synthetic textures and choose **Find Similar Images**. The dashboard encodes the selected texture locally and displays the five closest images from the original nine-image synthetic gallery. The public demo contains no clinical images, participant identifiers, answer mappings, or Ground Truth reveal control.

## Clinical workflow context

Sequential digital dermoscopy compares successive images of a skin lesion across follow-up visits. The DICOM dermoscopy supplement describes a longitudinal tracking workflow using persistent lesion labels and time-point information. Published work on longitudinal lesion correspondence also identifies matching lesions across scans as a distinct technical challenge. LesionLink focuses on the narrower retrieval subtask: shortlisting visually similar candidates for human review, not diagnosing cancer or determining whether a lesion has changed.

References: [DICOM Supplement 212 — Dermoscopy, longitudinal lesion tracking](https://dicom.nema.org/medical/dicom/Final/sup221_ft_dermoscopy.pdf) · [Huang et al. (2023), Skin Lesion Correspondence Localization in Total Body Photography](https://pubmed.ncbi.nlm.nih.gov/37576124/) · [Huang et al. (2026), Revisiting Lesion Tracking in 3D Total Body Photography](https://pubmed.ncbi.nlm.nih.gov/41650794/).

## Retrieval method

The project documentation describes a frozen DINOv2-small vision encoder. It specifies resizing the short edge to 256 pixels, a 224 × 224 center crop, ImageNet normalization, and a unit-normalized CLS feature. Query/gallery cosine similarity is described as a dot product of normalized vectors with stable descending ranking. The documented research protocol restricts each query to its participant-specific eligible next-visit gallery and names Histogram and ORB as comparison baselines. These research-pipeline details were not independently confirmed against protected inputs or a clinical run in this review. The permitted public demo code and synthetic tests verify only the separate synthetic path.

## Evaluation and evidence status

The project documents a retrospective Validation protocol using retrieval measures such as Recall@1, Recall@5, and mean reciprocal rank (MRR), with Histogram and ORB comparisons. Recall@k asks whether the expected candidate appears within the first k ranked results; MRR summarizes the reciprocal rank of the expected candidate. The exact cohort inclusion rules, denominator handling, participant aggregation, and confidence-interval implementation have not been independently checked in this release review.

The frozen evaluation outputs and evaluator needed to reproduce the documented clinical figures were not available in the permitted public staging files. This review did not access the protected research workspace. Therefore this README intentionally reports no numerical clinical-performance results. **Video disclosure:** the owner-approved project demo video retains historical Validation figures previously recorded in project documentation and the earlier dashboard. Those figures are project-reported historical values, not independently reproduced or verified by this public release review. Their presence in the video must not be interpreted as independent validation; the public synthetic demo and its tests do not reproduce or substantiate those clinical figures. A synthetic demo test verifies only the synthetic retrieval path; it does not validate the clinical method or establish a clinical result. See [Evaluation evidence status](reports/evaluation_evidence_status.md) for the public verification limits.

**Software verification (not clinical evaluation):** GitHub Actions on Windows Server 2025 / Python 3.14.10 ran the safe offline synthetic subset: 25 tests, 24 passed, 0 failed, and 1 skipped (junction creation was not attempted). Two tests requiring real pretrained DINOv2 weights were excluded; no model weights or clinical data were loaded. These checks cover synthetic bundle validation, reproducibility, public-surface constraints, failure handling, and runtime-loader confinement; they do not measure clinical retrieval performance. See [detailed software test results](reports/software_test_results.md) for the run link, scope, and limitations.

## Independent Test status

Independent Test verification remains unresolved in the project documentation because pixel availability and recovery provenance are incomplete. This README does not claim Independent Test performance or generalisation.

## Who benefits, and who could be harmed

Potential beneficiaries include dermatologists and clinical researchers reviewing longitudinal dermoscopic image collections. LesionLink is intended to surface plausible candidate images for human review, not replace clinical judgment.

Potential harms include false matches that draw attention to the wrong lesion, missed matches that hide a relevant image, automation bias from similarity scores, and delays or inappropriate decisions if a ranking is treated as proof. Image quality, acquisition conditions, visit spacing, lesion appearance, and gallery composition can change retrieval quality. Clinical images and participant data also require strict privacy and access controls.

Every candidate requires human review. Do not use LesionLink to diagnose skin cancer or make treatment decisions.

## What we would do with another month

We would reconcile the Independent Test pixel inventory and recovery provenance, then run a pre-specified evaluation on a genuinely held-out cohort without using it for model selection. We would conduct a reader study with dermatology professionals, quantify false-match and missed-match costs, and assess performance across acquisition conditions and sites. We would also conduct structured customer discovery, test workflow integration, and complete accessibility and logo scalability reviews. Any prospective or clinical deployment would require appropriate governance, privacy review, and clinical oversight.

## Run locally

From the root of a prepared Windows checkout with Python 3.14, run **Start-Judge.ps1** in PowerShell. Open the loopback URL printed by Streamlit. Select a texture and choose **Find Similar Images**. The app returns five candidates. All candidates require human review.

For a fresh Windows checkout, create the environment, install the pinned dependencies, and download the exact model files once:

~~~powershell
python -m venv .judge-venv
.\.judge-venv\Scripts\python.exe -m pip install -r requirements-judge.txt
.\.judge-venv\Scripts\python.exe prepare_judge_model.py
.\Start-Judge.ps1
~~~

The model preparation script downloads only the three required files from the pinned DINOv2-small revision and verifies their SHA-256 hashes. The dashboard launcher then disables model downloads and runs locally. See [deployment instructions](DEPLOYMENT.md), [dependency pins](requirements-judge.txt), and the [dashboard guide](dashboard/README.md). No public trial URL has been verified.

The documented commands are for a prepared Windows setup. A clean dependency installation and fresh model download were not performed in the final readiness review.

## Architecture and troubleshooting

The [generator](build_public_demo.py) creates three query textures and nine gallery textures from equations and seeded noise. The [loader](dashboard/public_runtime.py) checks the descriptor, image hashes, and nine synthetic vectors. The [retrieval service](dashboard/retrieval_service.py) encodes the selected query and ranks all nine candidates. The [dashboard](dashboard/app.py) keeps each browser session's results separate.

If bundle verification fails, check that the complete public_demo directory and the launcher's fingerprint belong to the same release. If the encoder is unavailable, run [prepare_judge_model.py](prepare_judge_model.py) and check the three local model files against the hashes in the loader. Restart after restoring approved files. The [public tests](tests/test_public_judge.py) exercise these failure paths and independently check synthetic rankings.

## AI-tool disclosure

ChatGPT (OpenAI) and OpenAI Codex assisted with project planning, coding, debugging, and documentation. This public release makes no numerical clinical-performance claim: the frozen evaluator and outputs required to independently reproduce historical Validation figures were not available in the permitted release evidence.

## Attribution and licences

Dataset: Ghahari, Nima, Caffery, Liam, Betz-Stablein, Brigid, Mothershaw, Adam, Jayasinghe, Dilki, Primiero, Clare, Chandra, Shekhar S., Torrano, Joachim, Soyer, H. Peter and Janda, Monika (2025). *A longitudinal dataset of tile and corresponding dermoscopic images with metadata for identifying skin cancers*. The University of Queensland. DOI: [10.48610/a13deaf](https://doi.org/10.48610/a13deaf). UQ records the dataset as Open Access with Permitted Re-use with Acknowledgement. The dataset terms are separate from the article licence.

Dataset article: Ghahari et al. (2025), *Scientific Data* 12, 1602, DOI [10.1038/s41597-025-05880-2](https://doi.org/10.1038/s41597-025-05880-2). The article record identifies a CC BY-NC-ND 4.0 licence. The authors' extraction code is [Longitudinal_skin_images](https://github.com/Nimaghahari/Longitudinal_skin_images).

Model: Meta AI, [DINOv2-small](https://huggingface.co/facebook/dinov2-small), revision `ed25f3a31f01632728cabb09d1542f84ab7b0056`, Apache-2.0. Recorded checkpoint SHA-256: `ae1e99fcefd534ed978cdeb8326f08030c96e28a7b81ffcbc98a857c84d14be1`.

The public release contains the synthetic demo and its verification tests. Keep the UQ dataset citation and the model attribution with any public derivative or research output.

## Limitations and safety

- The system was developed and evaluated retrospectively on one longitudinal research dataset.
- Validation performance does not establish prospective clinical utility, generalisation, or patient benefit.
- Image quality, acquisition conditions, visit spacing, lesion appearance, and gallery composition can change retrieval quality.
- False matches and missed matches are expected failure modes.
- Participant-restricted galleries reduce cross-person confusion in this protocol but do not solve identity or clinical risk in other settings.
- The public demo uses synthetic textures and cannot demonstrate clinical effectiveness.
- Do not publish clinical images, participant identifiers, raw manifests, absolute paths, image receipts, feature caches, or model weights in a public repository.
- Confirm dataset acknowledgement terms and resolve the Independent Test provenance discrepancy before making any held-out performance claim.
