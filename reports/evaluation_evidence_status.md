# Evaluation Evidence Status

The project documentation describes a retrospective Validation protocol using Recall@1, Recall@5, and mean reciprocal rank (MRR), with Histogram and ORB comparison baselines.

The frozen clinical evaluator and output artifacts needed to independently reproduce cohort counts, denominators, aggregation, confidence intervals, and baseline comparisons were not available in the permitted public staging evidence reviewed for this release. The protected research workspace was not accessed. Accordingly, this public release intentionally withholds numerical clinical-performance claims.

Independent Test verification remains unresolved because image availability and recovery provenance are incomplete in the available project documentation. No Independent Test performance or generalisation claim is made.

The public synthetic demo uses generated textures and a separate nine-image gallery. Its tests verify synthetic software behavior only; they do not validate the clinical retrieval method or establish clinical performance.

Before publishing clinical performance numbers, the team must provide a sanitized evaluator, frozen split identity, query/participant/candidate denominators, positive-match definition, aggregation formulas, baseline parity, confidence-interval method and seed, and independently reproducible outputs. Independent Test claims additionally require resolved image availability and recovery provenance.
