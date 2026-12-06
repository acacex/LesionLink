# Public software test results

**Scope:** safe offline synthetic software checks only. These results are not a clinical evaluation and do not establish diagnostic accuracy, clinical retrieval performance, or generalisation.

## Executed test subset

**Recorded result:** 25 tests ran, 22 passed, 0 failed, and 3 were skipped (2.061 seconds) in the prepared offline Python environment. The executed subset covered synthetic bundle and schema validation, generated-texture reproducibility, public-surface constraints, missing-model failure behavior, a UI regression guard that prevents unverified clinical figures from appearing in the dashboard, and validation-loader confinement against temporary synthetic fixtures.

The 3 skipped checks require file symlink, directory symlink, or junction creation that the test environment did not support. Two tests requiring the real pretrained DINOv2 weights (`test_real_rankings` and `test_no_research_reads_during_real_search`) were excluded from this run. No model weights were loaded in this 25-test run.

## Not verified by this test run

- Fresh dependency installation or a fresh model download
- Docker build or runtime
- Live browser, loopback launcher, or CPU DINOv2 ranking in this 25-test run
- External judge access or authentication
- Windows serving-account isolation
- Independent Test performance or any clinical performance metric

The tests use generated synthetic content and temporary fixtures. No clinical research dataset or protected research workspace was accessed for this test run. Synthetic software checks must not be interpreted as evidence of clinical effectiveness.

The public test source is [`tests/test_public_judge.py`](../tests/test_public_judge.py). A separate historical local browser and real-model verification snapshot is documented in [Public Judge Mode verification](public_judge_verification.md); that older record is not a rerun of this 25-test subset or a verification of the current `main` commit.
