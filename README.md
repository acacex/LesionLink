# LesionLink

![LesionLink mark](assets/lesionlink-mark.svg)

Patient-specific retrieval of the same skin lesion across follow-up visits.

LesionLink is a research prototype for a practical review task: given a dermoscopic image from an earlier visit, rank likely corresponding images from the same participant's eligible later visit. It is intended for hackathon judges, clinical researchers, and developers evaluating longitudinal image retrieval. It is not a skin cancer detector, diagnostic system, or substitute for clinical assessment.

## What the demo does

Select one of three original synthetic textures and choose **Find Similar Images**. The dashboard encodes the selected texture locally and displays the five closest images from the original nine-image synthetic gallery. The public demo contains no clinical images, participant identifiers, answer mappings, or Ground Truth reveal control.

## Retrieval method

The research method uses the frozen DINOv2-small vision encoder. The processor resizes the short edge to 256 pixels, takes a 224 × 224 center crop, rescales and normalizes with ImageNet statistics, and extracts the unit-normalized CLS feature. Query and gallery features are compared with cosine similarity, implemented as a dot product of normalized vectors. Candidates are ranked with stable descending order.

The research protocol restricts each query to its participant-specific eligible next-visit gallery. Histogram and ORB are retained as comparison baselines. The public judge demo uses the same feature definition on synthetic textures and does not use research images or answer labels.

## Evaluation: retrospective Validation

The frozen retrospective Validation run contains 2,135 queries from 47 contributing participants and 74,317 query-candidate comparisons. The following figures are recorded in the frozen project evaluation artifacts:

| Method | Recall@1 | Recall@5 | MRR |
|---|---:|---:|---:|
| DINOv2-small, micro | 63.5% | 86.2% | 0.7342 |
| DINOv2-small, participant macro | 73.3% | 92.7% | 0.8159 |
| Histogram, micro | 37.8% | 68.6% | 0.5183 |
| ORB, micro | 11.7% | 35.5% | 0.2462 |

The participant-macro MRR gain for DINOv2-small over Histogram was 0.17596, with a 95% participant-bootstrap interval of 0.14088–0.21334. The DINOv2 threshold of 0.94289911 was fitted on Validation negatives and applies only to that retrospective protocol. These are retrieval metrics, not diagnostic accuracy or clinical outcome measures.

The synthetic judge demo displays cosine similarity within its own nine-image gallery. Those synthetic scores are not clinical performance estimates.

## Independent Test status

Independent Test verification remains unresolved because pixel availability and recovery provenance are incomplete. The model-selection record states that no held-out ranking was used for model selection. Historical Test score artifacts therefore do not establish a verified Independent Test result. This repository does not claim Independent Test performance or use those historical figures as evidence of generalisation.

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

## Architecture and troubleshooting

The [generator](build_public_demo.py) creates three query textures and nine gallery textures from equations and seeded noise. The [loader](dashboard/public_runtime.py) checks the descriptor, image hashes, and nine synthetic vectors. The [retrieval service](dashboard/retrieval_service.py) encodes the selected query and ranks all nine candidates. The [dashboard](dashboard/app.py) keeps each browser session's results separate.

If bundle verification fails, check that the complete public_demo directory and the launcher's fingerprint belong to the same release. If the encoder is unavailable, run [prepare_judge_model.py](prepare_judge_model.py) and check the three local model files against the hashes in the loader. Restart after restoring approved files. The [public tests](tests/test_public_judge.py) exercise these failure paths and independently check synthetic rankings.

## AI-tool disclosure

ChatGPT (OpenAI) and OpenAI Codex assisted with project planning, coding, debugging, and documentation. Reported research metrics come from the project's frozen evaluation artifacts, not AI-generated estimates.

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
