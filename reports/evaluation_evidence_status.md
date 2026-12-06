# Evaluation Evidence Status

The project documentation describes a retrospective Validation protocol using Recall@1, Recall@5, and mean reciprocal rank (MRR), with Histogram and ORB comparison baselines.

The frozen clinical evaluator and output artifacts needed to independently reproduce cohort counts, denominators, aggregation, confidence intervals, and baseline comparisons were not available in the permitted public staging evidence reviewed for this release. The protected research workspace was not accessed. Accordingly, this public release intentionally withholds numerical clinical-performance claims.

## Accompanying demo-video disclosure

The owner has elected to retain the completed demo video unchanged, including historical Validation figures shown in that video. The figures can be traced to values recorded in the archived pre-revision README and hard-coded dashboard display, but the permitted public evidence does not contain the evaluator and output artifacts needed to reproduce them. They are therefore described as **historical project-reported figures, not independently verified results**. Their appearance in the video is not evidence that this release review reproduced or validated them. No such figures are presented as verified results in this README or the public synthetic demo.

Independent Test verification remains unresolved because image availability and recovery provenance are incomplete in the available project documentation. No Independent Test performance or generalisation claim is made.

The public synthetic demo uses generated textures and a separate nine-image gallery. Its tests verify synthetic software behavior only; they do not validate the clinical retrieval method or establish clinical performance.

## Software verification (not clinical evaluation)

GitHub Actions run [47637623016](https://github.com/acacex/LesionLink/actions/runs/47637623016) completed on Windows Server 2025 / Python 3.14.10 with 25 tests: 24 passed, 0 failed, and 1 skipped (the junction-creation test was not attempted). Two tests requiring real pretrained DINOv2 weights were excluded; no model weights were loaded. The executed tests cover synthetic bundle/schema checks, generated-texture reproducibility, public-surface constraints, missing-model failure behavior, the UI regression guard against unverified clinical figures, and validation-loader confinement against temporary synthetic fixtures. These results describe software checks only and must not be interpreted as clinical retrieval performance. See [software test results](software_test_results.md) for the detailed scope.

Before publishing clinical performance numbers, the team must provide a sanitized evaluator, frozen split identity, query/participant/candidate denominators, positive-match definition, aggregation formulas, baseline parity, confidence-interval method and seed, and independently reproducible outputs. Independent Test claims additionally require resolved image availability and recovery provenance.
