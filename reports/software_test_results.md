# Public software test results

**Scope:** safe offline synthetic software checks only. These results are not a clinical evaluation and do not establish diagnostic accuracy, clinical retrieval performance, or generalisation.

## Automated Windows CI — current main release

**Verified 6 December 2026:** GitHub Actions run [47637623016](https://github.com/acacex/LesionLink/actions/runs/47637623016) on PR #2 commit `a3f4f1c902b77ebf701068dd734499b296957f73` completed successfully on Windows Server 2025 with Python 3.14.10. It ran 25 tests: **24 passed, 0 failed, 1 skipped** (1.703 seconds). The skipped check was the directory-junction escape test because the portable test runner explicitly does not attempt Windows `mklink` junction creation. Post-merge confirmation: GitHub Actions run [47638164906](https://github.com/acacex/LesionLink/actions/runs/47638164906) on merged `main` commit `7ffd3efb0836dc2f186277ded46225e6b573a4f3` also completed successfully with the same result: 25 tests, 24 passed, 0 failed, 1 skipped (1.030 seconds).

Latest-main confirmation: GitHub Actions run [47638249809](https://github.com/acacex/LesionLink/actions/runs/47638249809) on commit `04712d0dd2a3be9d087ff54e880299da62cb7cc3` completed successfully: 25 tests, 24 passed, 0 failed, 1 skipped (1.610 seconds).

The workflow installs only `requirements-dashboard.txt`, uses read-only repository permissions, and runs the offline synthetic test subset. It explicitly excludes the two tests that require pretrained DINOv2 weights (`test_real_rankings` and `test_no_research_reads_during_real_search`). **No model weights or clinical data were loaded.**

## Earlier prepared-environment run

A separate earlier local run recorded 25 tests: 22 passed, 0 failed, and 3 skipped (2.061 seconds). Its three skips involved file-symlink, directory-symlink, and junction setup that the environment did not support. This is a historical result, not the current CI result.

## Test coverage

The executed subset covers synthetic bundle/schema validation, generated-texture reproducibility, public-surface constraints, missing-model failure behavior, a UI regression guard that prevents unverified clinical figures from appearing in the dashboard, and validation-loader confinement against temporary synthetic fixtures.

## Not verified by these test runs

- Fresh model download or independent validation of the clinical evaluator
- Docker build or runtime
- Live browser, loopback launcher, or CPU DINOv2 ranking in this CI run
- External judge access or authentication
- Windows serving-account isolation and research-workspace ACL enforcement
- Independent Test performance or any clinical performance metric

The tests use generated synthetic content and temporary fixtures. No clinical research dataset or protected research workspace was accessed for these runs. Synthetic software checks must not be interpreted as evidence of clinical effectiveness.

The public test sources are [`tests/test_public_judge.py`](../tests/test_public_judge.py), [`tests/test_validation_runtime_loader.py`](../tests/test_validation_runtime_loader.py), and the CI runner [`tests/run_safe_offline.py`](../tests/run_safe_offline.py). A separate historical local browser and real-model verification snapshot is documented in [Public Judge Mode verification](public_judge_verification.md); that older record is not a rerun of the current browser/model checks.
